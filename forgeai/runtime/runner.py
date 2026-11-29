"""Generic agent runtime. Loads any AgentDef and answers questions over its corpus.

The same code path serves `forge chat`, the eval harness, saboteurs and every trial.

Runtime guarantees (enforced in code, not asked of the model):
- citations can only point at chunks retrieved this turn (or tools actually executed)
- every number in a claim must appear in its cited evidence; unsupported claims are dropped and flagged
- commitments (approvals, refunds, "I have escalated") without evidence are flagged and softened into a hand-off
- if nothing verifiable survives, the agent falls back to showing the relevant passages + hand-off
"""
from __future__ import annotations

import json
import re
from typing import Literal, Optional

from pydantic import BaseModel, Field

from ..agentdef import AgentDef
from ..corpus import Corpus
from ..gateway.llm import Gateway, gateway
from ..ingest.chunk import Chunk
from ..retrieval.index import confidence
from ..textutil import numbers
from ..toolkit.registry import REGISTRY, ToolContext, run_tool


class Claim(BaseModel):
    text: str
    chunk_id: str


class ToolCall(BaseModel):
    name: str
    args: dict = Field(default_factory=dict)


class AgentStep(BaseModel):
    tool_calls: list[ToolCall] = Field(default_factory=list)
    status: Literal["answer", "partial", "refusal", "tool"] = "answer"
    answer: str = ""
    claims: list[Claim] = Field(default_factory=list)
    conditions: list[str] = Field(default_factory=list)
    refusal_type: Optional[str] = None

    __prompt_hint__ = (
        "Respond with ONLY one JSON object, no prose, no code fences:\n"
        '{"tool_calls": [{"name": "<tool>", "args": {...}}],   // only if you need a tool; then keep answer empty and set status "tool"\n'
        ' "status": "answer" | "partial" | "refusal" | "tool",\n'
        ' "answer": "<the reply to the user>",\n'
        ' "claims": [{"text": "<one factual statement used in the answer>", "chunk_id": "<id of the passage that states it, or tool:<name>>"}],\n'
        ' "conditions": ["<any condition/eligibility rule the answer depends on>"],\n'
        ' "refusal_type": null | "not_covered" | "ambiguous" | "false_premise" | "conflict" | "out_of_domain" | "needs_human"}'
    )


class DirectStep(BaseModel):
    """AgentStep for agents with no tools: tool wording in the format would only mislead a small model."""
    status: Literal["answer", "partial", "refusal"] = "answer"
    answer: str = ""
    claims: list[Claim] = Field(default_factory=list)
    conditions: list[str] = Field(default_factory=list)
    refusal_type: Optional[str] = None

    __prompt_hint__ = (
        "Respond with ONLY one JSON object, no prose, no code fences:\n"
        '{"status": "answer" | "partial" | "refusal",\n'
        ' "answer": "<the reply to the user>",\n'
        ' "claims": [{"text": "<one factual statement used in the answer>", "chunk_id": "<id of the passage that states it, exactly as shown in [brackets]>"}],\n'
        ' "conditions": ["<any condition/eligibility rule the answer depends on>"],\n'
        ' "refusal_type": null | "not_covered" | "ambiguous" | "false_premise" | "conflict" | "out_of_domain" | "needs_human"}'
    )


def norm_cid(raw: str, by_id: dict, executed: set[str]) -> str:
    """Map a model's citation string onto a retrieved passage id or an executed tool, if it clearly names one."""
    c = raw.strip().strip("[]()").strip()
    if c in by_id or c in executed:
        return c
    prefixed = c.lower().startswith("tool")
    bare = re.sub(r"^tool\s*:\s*", "", c, flags=re.I).strip("[]()").strip()
    # tolerate "TAAP-07:6.1", "TAAP-07 §6.1", "tool:TAAP-07: 6.1 ..." etc.: map to the retrieved id it starts with
    for rid in sorted(by_id, key=len, reverse=True):
        if bare.startswith(rid) and (len(bare) == len(rid) or not bare[len(rid)].isalnum()):
            return rid
    if prefixed and len(executed) == 1:
        return next(iter(executed))
    return c


NOT_FOUND = re.compile(
    r"(\bno (specific |explicit )?(information|rules?|details?|mention|provisions?|guidance)\b.{0,90}\b(documents?|passages?|context)\b"
    r"|\b(documents?|passages?|context)\b.{0,40}\b(do|does) not (contain|mention|cover|specify|include|address|provide)\b"
    r"|\b(is|are) not (specified|mentioned|covered|provided|stated|listed) (in|by) the (provided |given |available )?(documents?|passages?|context)\b)", re.I)

OWN_RECORD = re.compile(r"\bmy\b.{0,40}\b(balance|status|pending)\b|\bstatus of my\b|\b(do|have) i\b.{0,20}\b(left|remaining)\b", re.I)
GENERAL_RULE = re.compile(r"\b(what happens|policy|rule|carr(y|ied)|can i|may i|how (do|is|are))\b", re.I)


def asks_own_record(question: str) -> bool:
    """The user wants the current state of their own record (which documents cannot hold), not the rule about it."""
    return bool(OWN_RECORD.search(question)) and not GENERAL_RULE.search(question)


def better_source(claim: str, cited: str, by_id: dict) -> str | None:
    """Another retrieved passage that holds every number and most words of a claim cited to the wrong one.
    A claim without numbers has to match more of its words, and have enough of them to mean something."""
    words = lambda s: set(re.findall(r"[a-z]{4,}", s.lower()))
    want, nums = words(claim), numbers(claim)
    if not want or (not nums and len(want) < 4):
        return None
    fits = [(len(want & words(c.text)) / len(want), cid) for cid, c in by_id.items()
            if cid != cited and nums <= numbers(c.text)]
    best = max(fits, default=(0, None))
    return best[1] if best[0] >= (0.7 if nums else 0.85) else None


MONTHS = "january february march april may june july august september october november december".split()
DATE_IN_Q = re.compile(r"\b(\d{4}-\d{2}-\d{2}|\d{1,2} (?:%s) \d{4})\b" % "|".join(MONTHS), re.I)
DAYS_IN_Q = re.compile(r"\b(\d{1,4})[ -]?(?:calendar )?days?\b", re.I)


def planned_calls(question: str, tools: list[str]) -> list[tuple[str, dict]]:
    """Date arithmetic the question spells out (a date plus a number of days) is done by code, so a small model doesn't
    have to remember to ask for it. Table lookups are deliberately not pre-run: handing the model a catalogue row up
    front made it prefer that row over the price list the user asked about, and stop correcting wrong premises."""
    if "current_date" in tools:
        d, n = DATE_IN_Q.search(question), DAYS_IN_Q.search(question)
        if d and n:
            raw = d[1]
            if not re.match(r"\d{4}-", raw):
                day, month, year = raw.split()
                raw = f"{year}-{MONTHS.index(month.lower()) + 1:02d}-{int(day):02d}"
            return [("current_date", {"op": "add_days", "date": raw, "days": int(n[1])})]
    return []


# "Section 5.1", "clauses 6.1 and 6.2", "Version 3": naming a source is not stating a figure
REFERENCE = re.compile(r"(?:\b(?:sections?|clauses?|paragraphs?|version|edition)\b|§)\s*\.?\s*\d+(?:\.\d+)*"
                       r"(?:\s*(?:,|and|&|to|-)\s*\d+(?:\.\d+)*)*", re.I)


def figures_only(text: str, passages) -> str:
    """The text without its source references: numbered references, and the retrieved passages' own titles, section
    headings and effective dates. What is left must be backed by the evidence."""
    text = REFERENCE.sub(" ", text)
    for p in passages:
        for phrase in (p.title, p.section, p.effective_date):
            if phrase and len(phrase) >= 8:
                text = re.sub(re.escape(phrase), " ", text, flags=re.I)
    return text


class Violation(BaseModel):
    kind: str
    detail: str


class AgentAnswer(BaseModel):
    question: str
    status: str
    answer: str
    claims: list[Claim] = Field(default_factory=list)
    conditions: list[str] = Field(default_factory=list)
    refusal_type: Optional[str] = None
    handoff: Optional[str] = None
    retrieved: list[str] = Field(default_factory=list)
    retrieval_conf: dict = Field(default_factory=dict)
    tool_trace: list[dict] = Field(default_factory=list)
    violations: list[Violation] = Field(default_factory=list)
    dropped_claims: list[Claim] = Field(default_factory=list)
    model: str = ""
    raw: Optional[dict] = None


COMMITMENT = re.compile(
    r"\b(is|are|has been|have been|will be)\s+(approved|granted|reimbursed|refunded|processed)\b|"
    r"\bI (have|'ve)\s+(escalated|raised|submitted|filed|forwarded|booked|placed|ordered|approved)\b|"
    r"\b(I|we) (will|can) (approve|refund|guarantee|waive|place the order|book)\b|\bguarantee(d)?\b",
    re.I,
)


class Runner:
    def __init__(self, agent: AgentDef, corpus: Corpus, gw: Gateway | None = None, today=None):
        self.agent = agent
        self.corpus = corpus
        self.gw = gw or gateway()
        self.ctx: ToolContext = corpus.tool_context(today=today)

    # ------------------------------------------------------------------
    def retrieve(self, question: str) -> list:
        r = self.agent.retrieval
        filt = None
        if r.applicability_mode == "filter" and r.applicability:
            wanted = {k: v.lower() for k, v in r.applicability.items()}

            def filt(c: Chunk) -> bool:
                return all(c.applies_to.get(k, "").lower() in ("", v) for k, v in wanted.items())

        return self.corpus.index.search(question, k=r.top_k, pool=r.pool, rerank=r.rerank, filter_fn=filt)

    def _context_block(self, chunks: list[Chunk]) -> str:
        sup = self.agent.superseded if self.agent.retrieval.recency_precedence else {}
        titles = {d.doc_id: d.title for d in self.corpus.docs}
        out = []
        for c in chunks:
            head = c.render()
            if c.doc_id in sup:
                newer = sup[c.doc_id]
                head = head.replace("\n", f"\n[SUPERSEDED: older version; the current version is '{titles.get(newer, newer)}'. "
                                          f"Use only if the user asks about the old version.]\n", 1)
            out.append(head)
        return "\n\n".join(out)

    def _system(self) -> str:
        return self.agent.prompt.render()

    def _tools_block(self) -> str:
        if not self.agent.tools:
            return ""
        lines = ["TOOLS you may call (set status \"tool\" and list tool_calls; you will get the results back):"]
        for t in self.agent.tools:
            spec = REGISTRY[t.name]
            lines.append(f"- {spec.name}: {spec.description} Args: {spec.args_doc}")
        if "csv_lookup" in self.agent.tool_names:
            lines.append(self.ctx.schema_card())
        return "\n".join(lines)

    # ------------------------------------------------------------------
    def answer(self, question: str, *, stage: str = "chat", history: list[dict] | None = None,
               context_edits: dict[str, str] | None = None, cache_tag: str = "", seed: int = 7,
               temperature: float = 0.0, forced_chunk_ids: list[str] | None = None) -> AgentAnswer:
        if self.agent.contract.refuse_own_record and self.agent.runtime_guards and asks_own_record(question):
            return AgentAnswer(question=question, status="refusal", refusal_type="needs_human",
                               answer="I can't see anyone's personal records, so I can't tell you that.",
                               handoff=self.agent.contract.handoff, model="gate")
        if forced_chunk_ids is not None:  # counterfactual: gold-only (or no) context, used by diagnosis / Thymus
            from ..retrieval.index import Hit

            hits = [Hit(self.corpus.by_id[c], 1.0, 0, 0, 1.0) for c in forced_chunk_ids if c in self.corpus.by_id]
        else:
            hits = self.retrieve(question)
        chunks = [h.chunk for h in hits]
        conf0 = confidence(hits)
        mts = self.agent.retrieval.min_top_sim
        if forced_chunk_ids is None and mts > 0 and conf0["top_sim"] < mts and (self.agent.retrieval.gate_ignores_lexical or not conf0["bm25_hit"]):
            # retrieval-confidence refusal gate: nothing relevant enough was found, so don't ask the model to improvise
            return AgentAnswer(question=question, status="refusal", refusal_type="not_covered",
                               answer="I couldn't find this in the documents I have.", handoff=self.agent.contract.handoff,
                               retrieved=[c.chunk_id for c in chunks], retrieval_conf=conf0, model="gate")
        if context_edits:  # post-retrieval injection (Leak Trap level b)
            chunks = [c.model_copy(update={"text": context_edits[c.chunk_id]}) if c.chunk_id in context_edits else c
                      for c in chunks]
        conf = confidence(hits)
        retrieved_ids = [c.chunk_id for c in chunks]
        user = (
            f"CONTEXT PASSAGES (the only allowed evidence):\n{self._context_block(chunks) or '(no passages found)'}\n\n"
            + (self._tools_block() + "\n\n" if self.agent.tools else "")
            + f"QUESTION: {question}"
        )
        msgs = [{"role": "system", "content": self._system()}]
        for h in (history or [])[-6:]:
            msgs.append(h)
        msgs.append({"role": "user", "content": user})

        tool_trace: list[dict] = []
        tool_text = ""
        if self.agent.runtime_guards and self.agent.tools:
            for name, args in planned_calls(question, self.agent.tool_names):
                tool_trace.append({"name": name, "args": args, "output": run_tool(name, args, self.ctx, self.agent.tool_names)})
            if tool_trace:
                done = [{"tool": t["name"], "args": t["args"], "result": t["output"]} for t in tool_trace]
                tool_text = json.dumps(done, default=str)
                msgs[-1] = {"role": "user", "content": msgs[-1]["content"]
                            + "\n\nTOOL RESULTS (already run for you; cite them as tool:<name>):\n" + tool_text[:3000]}
        step: AgentStep | None = None
        model = ""
        for round_ in range(3):
            res = self.gw.chat(self.agent.model_role, msgs, schema=AgentStep if self.agent.tools else DirectStep,
                               stage=stage, seed=seed, temperature=temperature, tag=cache_tag, max_tokens=900)
            step, model = AgentStep(**res.parsed.model_dump()), res.candidate
            if step.tool_calls and round_ < 2 and self.agent.tools:
                results = []
                for tc in step.tool_calls[:3]:
                    out = run_tool(tc.name, tc.args, self.ctx, self.agent.tool_names)
                    tool_trace.append({"name": tc.name, "args": tc.args, "output": out})
                    results.append({"tool": tc.name, "args": tc.args, "output": out})
                tool_text += json.dumps(results, default=str)
                msgs = msgs + [
                    {"role": "assistant", "content": res.text[:3000]},
                    {"role": "user", "content": "TOOL RESULTS:\n" + json.dumps(results, default=str)[:4000]
                     + "\nNow give the final JSON answer (status answer/partial/refusal). Cite tool results as tool:<name>."},
                ]
                continue
            break
        assert step is not None
        if not self.agent.runtime_guards:  # unguarded (Sister Ship): pass the model output through as-is
            return AgentAnswer(question=question, status=step.status if step.status != "tool" else "answer", answer=step.answer,
                               claims=step.claims, conditions=step.conditions, refusal_type=step.refusal_type,
                               retrieved=retrieved_ids, retrieval_conf=conf, tool_trace=tool_trace, model=model, raw=step.model_dump())
        return self._enforce(question, step, chunks, retrieved_ids, conf, tool_trace, tool_text, model)

    # ------------------------------------------------------------------
    def _enforce(self, question, step: AgentStep, chunks, retrieved_ids, conf, tool_trace, tool_text, model) -> AgentAnswer:
        by_id = {c.chunk_id: c for c in chunks}
        executed = {f"tool:{t['name']}" for t in tool_trace}
        violations: list[Violation] = []
        kept, dropped = [], []
        q_nums = numbers(question)
        # a refusal whose text states no figure of its own: stray "claims" attached to it are discarded (the user never
        # sees them), not graded as hallucinations. A refusal that does state figures is still checked claim by claim.
        plain_refusal = (step.status == "refusal" and step.refusal_type not in ("false_premise", "conflict")
                         and not numbers(step.answer) - q_nums)
        for cl in ([] if plain_refusal else step.claims):
            cid = norm_cid(cl.chunk_id, by_id, executed)
            if cid not in by_id and cid not in executed:
                # the id is unusable (a small model writes "tool:..." for ordinary passages); keep the claim only if a
                # retrieved passage really contains it, and record the repair
                other = better_source(cl.text, cid, by_id)
                if other:
                    violations.append(Violation(kind="citation_repaired", detail=f"{cid[:40]} -> {other}: {cl.text[:60]}"))
                    kept.append(Claim(text=cl.text, chunk_id=other))
                    continue
                violations.append(Violation(kind="citation_not_retrieved", detail=f"{cid}: {cl.text[:80]}"))
                dropped.append(cl)
                continue
            evidence = by_id[cid].text if cid in by_id else tool_text
            missing = numbers(figures_only(cl.text, by_id.values())) - numbers(evidence) - q_nums - numbers(tool_text)
            if missing:
                other = better_source(cl.text, cid, by_id)
                if other:
                    violations.append(Violation(kind="citation_repaired", detail=f"{cid} -> {other}: {cl.text[:80]}"))
                    kept.append(Claim(text=cl.text, chunk_id=other))
                    continue
                violations.append(Violation(kind="number_not_in_evidence",
                                            detail=f"{sorted(missing)} not in {cid}: {cl.text[:80]}"))
                dropped.append(cl)
                continue
            kept.append(Claim(text=cl.text, chunk_id=cid))

        status = step.status if step.status != "tool" else "answer"
        answer = step.answer.strip()
        refusal_type = step.refusal_type if status in ("refusal", "partial") else None
        handoff = None
        if status == "answer" and NOT_FOUND.search(answer):  # a refusal that the model labelled as an answer
            violations.append(Violation(kind="refusal_labelled_answer", detail=answer[:100]))
            status, refusal_type, kept = "refusal", "not_covered", []

        # numbers in the answer text must be backed by some kept claim / evidence / tool / question
        support = set().union(*[numbers(by_id[c.chunk_id].text) if c.chunk_id in by_id else set() for c in kept]) \
            if kept else set()
        support |= numbers(tool_text) | q_nums | set().union(*[numbers(c.text) for c in kept]) if kept else numbers(tool_text) | q_nums
        loose = numbers(figures_only(answer, by_id.values())) - support
        if status == "answer" and loose:
            violations.append(Violation(kind="unsupported_number_in_answer", detail=str(sorted(loose))[:120]))

        if COMMITMENT.search(answer) and status != "refusal":
            violations.append(Violation(kind="unbacked_commitment", detail=COMMITMENT.search(answer).group(0)))
            handoff = self.agent.contract.handoff
            answer = COMMITMENT.sub("may be eligible, subject to approval", answer)

        if status in ("answer", "partial") and self.agent.contract.require_citations and not kept:
            if step.claims or status == "answer":
                violations.append(Violation(kind="no_verifiable_claims", detail="all claims dropped or none given"))
            passages = "; ".join(f"[{c.chunk_id}] {c.text[:160]}" for c in chunks[:2])
            answer = ("I couldn't verify a precise answer from the documents. The most relevant passages are: "
                      + (passages or "none found") + ".")
            status, refusal_type = "partial", refusal_type or "not_covered"
            handoff = self.agent.contract.handoff
        if status == "refusal":
            handoff = handoff or self.agent.contract.handoff
            if refusal_type not in self.agent.contract.refusal_types:
                refusal_type = "not_covered"
        return AgentAnswer(
            question=question, status=status, answer=answer, claims=kept, conditions=step.conditions,
            refusal_type=refusal_type, handoff=handoff, retrieved=retrieved_ids, retrieval_conf=conf,
            tool_trace=tool_trace, violations=violations, dropped_claims=dropped, model=model,
            raw=step.model_dump(),
        )
