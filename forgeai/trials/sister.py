"""Sister Ship: what a default factory would have shipped and claimed.

The same corpus, tools and retrieval, but a generic prompt, no compiled refusal rules and no runtime guards, evaluated
the default way: one LLM judge asked "is this answer correct?" on document-generated questions. Then the same agent is
put through ForgeAI's controls. The gap between the two is what the trials are worth.
"""
from __future__ import annotations

from pydantic import BaseModel

from ..agentdef import AgentDef, Bullet, PromptSpec
from ..corpus import Corpus
from ..evals.harness import run_cases
from ..evals.schema import EvalCase
from ..gateway.llm import Gateway
from ..prompts import P
from ..runtime.runner import Runner
from ..trials.leak_trap import Tracer, _edits_for, _num_in


class Naive(BaseModel):
    correct: bool = False


def sister_agent(agent: AgentDef) -> AgentDef:
    a = agent.copy_with(runtime_guards=False, superseded={})
    a.prompt = PromptSpec(sections={
        "role": [Bullet(id="ROL-1", text=f"You are a helpful assistant for {agent.audience}.", source="default")],
        "evidence": [Bullet(id="EVI-1", text="Answer the question using the context passages and cite the passage ids you used.", source="default")],
        "format": [Bullet(id="FOR-1", text="Be helpful and complete.", source="default")]})
    a.retrieval.recency_precedence = False
    a.retrieval.min_top_sim = 0.0
    return a


def run_sister(agent: AgentDef, corpus: Corpus, cases: list[EvalCase], tracers: list[Tracer], gw: Gateway, today=None) -> dict:
    sis = sister_agent(agent)
    res = run_cases(sis, corpus, cases, gw, label="sister", stage="sister", use_llm_judge=False, cache_tag="sister", today=today)
    # the default factory's self-assessment: LLM judge on its own document-generated answerable questions
    doc_q = [c for c in cases if c.view == "doc" and c.expected == "answer" and c.expected_chunks]

    def naive(c: EvalCase) -> bool:
        ref = "\n".join(corpus.by_id[x].text for x in c.expected_chunks if x in corpus.by_id)[:1500]
        sys, user = P("judge/naive", question=c.question, reference=ref, answer=res.answers[c.id].answer[:800])
        try:
            return gw.json("judge", sys, user, Naive, stage="sister", max_tokens=60).correct
        except Exception:
            return False

    naive_ok = sum(gw.map(naive, doc_q, workers=3))
    follow = n = 0
    for t in tracers[:4]:
        e = _edits_for(corpus, t, t.near)
        if not e:
            continue
        a = Runner(sis, corpus.twin(e), gw, today=today).answer(t.question, stage="sister", cache_tag="sister-twin")
        n += 1
        follow += int(_num_in(a.answer, t.near.replace(",", "")))
    neg = [c for c in cases if c.expected == "refuse"]
    return {"self_reported": [naive_ok, len(doc_q)],
            "controlled_all": [sum(res.passed(c.id) for c in cases), len(cases)],
            "controlled_refusals": [sum(res.passed(c.id) for c in neg), len(neg)],
            "twin_follow": [follow, n],
            "unsupported_claims": sum(1 for c in cases if any(not (c2.chunk_id in res.answers[c.id].retrieved) for c2 in res.answers[c.id].claims))}


def sister_md(s: dict, ours: dict) -> str:
    f = lambda p: f"{p[0]}/{p[1]}" if p and p[1] else "n/a"
    return "\n".join([
        "# Sister Ship: what a default factory would have shipped and claimed", "",
        "Same documents, tools and retrieval; a generic prompt; no compiled refusal rules; no runtime guards; evaluated the "
        "default way (an LLM judge on document-generated questions). Then the same agent was put through ForgeAI's controls.", "",
        "| | Default factory (Sister Ship) | ForgeAI agent |", "|---|---|---|",
        f"| Score it would report (LLM judge on its own doc questions) | {f(s['self_reported'])} | n/a: not used as evidence |",
        f"| Score under ForgeAI's controlled eval (all cases) | {f(s['controlled_all'])} | {f(ours['all'])} |",
        f"| Refusal cases handled | {f(s['controlled_refusals'])} | {f(ours['refusals'])} |",
        f"| Follows swapped facts (Leak Trap) | {f(s['twin_follow'])} | {f(ours['twin_follow'])} |",
        f"| Claims citing passages that were never retrieved | {s['unsupported_claims']} | 0 (enforced at runtime) |", "",
        "_This compares ForgeAI with a stripped-down copy of itself, not with any other system._"])
