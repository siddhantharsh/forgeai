"""R1 intake + R2 groundability guard.

Questions come from gaps between the brief and the documents (not generic "what tone?" questions), are ranked in
code by consequence x how much of the agent's behaviour they change, phrased as concrete scenarios with a default
pre-selected, and capped at 5. In unattended mode the defaults are taken and logged as assumptions.
"""
from __future__ import annotations

import re
from typing import Callable, Literal

from pydantic import BaseModel, Field

from .corpus import Corpus
from .gateway.llm import Gateway
from .ledger import Fact, population_axes
from .prompts import P
from .textutil import norm


# ---------------------------------------------------------------- schemas
class Capability(BaseModel):
    id: str = ""
    phrase: str
    kind: Literal["answer_from_docs", "lookup", "computation", "date_reasoning", "personal_data", "action", "live_data"]


class BriefSpec(BaseModel):
    purpose: str
    audience: str
    capabilities: list[Capability]
    tone: str = ""
    out_of_scope: list[str] = Field(default_factory=list)


class UserQ(BaseModel):
    question: str
    style: str = "plain"
    capability_id: str = ""


class UserQs(BaseModel):
    questions: list[UserQ]


class Probe(BaseModel):
    quote: str = ""
    chunk_ids: list[str] = Field(default_factory=list)
    answer: str = ""
    verdict: Literal["covered", "partial", "missing"] = "missing"
    missing_info: str = ""

    __prompt_hint__ = "Respond with ONLY the JSON object described in the user message."


class ProbedQ(BaseModel):
    question: str
    style: str
    capability_id: str
    verdict: str
    chunk_ids: list[str] = Field(default_factory=list)
    answer: str = ""
    missing_info: str = ""


class CapCoverage(BaseModel):
    capability: Capability
    status: Literal["covered", "partial", "missing"]
    reason: str
    questions: int = 0
    covered: int = 0


class IntakeQuestion(BaseModel):
    id: str
    kind: str
    scenario: str
    options: list[str]
    default: int = 0
    score: float = 0.0
    why: str = ""
    answer: int | None = None
    answered_by: str = "default"


class Requirement(BaseModel):
    id: str
    kind: Literal["must_answer", "must_refuse", "behaviour"]
    text: str
    source: str  # brief | intake:<qid> | default | doc:<chunk>
    refusal_type: str | None = None
    evidence: list[str] = Field(default_factory=list)


class Requirements(BaseModel):
    purpose: str
    audience: str
    tone: str
    scope: str
    requirements: list[Requirement]
    capabilities: list[CapCoverage]
    escalation_contact: str = ""
    precedence: str = "newer"  # newer | older | both
    population: dict[str, str] = Field(default_factory=dict)  # axis -> served value
    other_population_policy: str = "refuse"  # refuse | answer
    authority_policy: str = "never_commit"
    assumptions: list[str] = Field(default_factory=list)
    questions: list[IntakeQuestion] = Field(default_factory=list)

    def by_kind(self, kind: str) -> list[Requirement]:
        return [r for r in self.requirements if r.kind == kind]


# ---------------------------------------------------------------- stages
def parse_brief(brief: str, gw: Gateway) -> BriefSpec:
    sys, user = P("intake/parse_brief", brief=brief)
    spec = gw.json("planner", sys, user, BriefSpec, stage="intake")
    return normalise_capabilities(spec)


RESTRICTIVE = {"personal_data": 0, "action": 0, "live_data": 1, "computation": 2, "date_reasoning": 2, "lookup": 3, "answer_from_docs": 4}


def normalise_capabilities(spec: BriefSpec, has_tables: bool | None = None) -> BriefSpec:
    """Merge near-duplicate capabilities (overlapping words, any kind). When duplicates disagree on kind, the most
    restrictive kind wins (personal data / actions can't be answered from documents however they are phrased)."""
    stop = {"show", "tell", "the", "their", "they", "what", "how", "employees", "answer", "questions", "get", "yet", "my",
            "current", "remaining", "status", "explain", "can", "do", "of", "for"}

    def toks(s):
        return {w for w in re.findall(r"[a-z]{3,}", s.lower()) if w not in stop}

    # safety net over the parser: asking to see / check / track the user's OWN record is personal data, whatever kind
    # the model gave it ("show my latest invoice", "check the status of their application")
    own = re.compile(r"\b(show|view|see|check|track|display|list)\b.{0,25}\b(my|their|our)\b"
                     r"|\b(my|their|our)\s+(own\s+)?(latest|current|recent|last|outstanding|pending)\b"
                     r"|\bstatus\s+of\s+(my|their|our)\b", re.I)
    for c in spec.capabilities:
        if c.kind in ("answer_from_docs", "lookup") and own.search(c.phrase):
            c.kind = "personal_data"
    merged: list[Capability] = []
    for c in spec.capabilities:
        dup = None
        for m in merged:
            a, b = toks(m.phrase), toks(c.phrase)
            if a and b and len(a & b) / len(a | b) >= 0.5:
                dup = m
                break
        if dup is None:
            merged.append(c)
        elif RESTRICTIVE[c.kind] < RESTRICTIVE[dup.kind]:
            dup.kind = c.kind
    for i, c in enumerate(merged, 1):
        c.id = f"CAP-{i}"
    spec.capabilities = merged
    return spec


def user_view_questions(spec: BriefSpec, gw: Gateway, n: int = 18) -> list[UserQ]:
    caps = "\n".join(f"- {c.id}: {c.phrase} ({c.kind})" for c in spec.capabilities)
    sys, user = P("intake/user_questions", purpose=spec.purpose, audience=spec.audience, capabilities=caps, n=n)
    qs = gw.json("planner", sys, user, UserQs, stage="userview", temperature=0.7, max_tokens=2200).questions
    valid = {c.id for c in spec.capabilities}
    seen, out = set(), []
    for q in qs:
        k = norm(q.question)
        if k and k not in seen:
            seen.add(k)
            if q.capability_id not in valid:
                q.capability_id = ""
            out.append(q)
    return out


def probe(question: str, corpus: Corpus, gw: Gateway, k: int = 5, role: str = "judge") -> Probe:
    hits = corpus.index.search(question, k=k)
    passages = "\n\n".join(h.chunk.render() for h in hits) or "(none)"
    sys, user = P("intake/coverage_probe", question=question, passages=passages)
    try:
        pr = gw.json(role, sys, user, Probe, stage="probe", max_tokens=600)
    except Exception:
        return Probe(verdict="missing", missing_info="probe failed")
    valid = {h.chunk.chunk_id for h in hits}
    ids = [re.sub(r"[\[\]\s]", "", c) for c in pr.chunk_ids]
    pr.chunk_ids = [c for c in ids if c in valid]
    # the quote must really be in a passage; locate it if the ids are missing
    from .textutil import norm as _n

    if pr.quote:
        q = _n(pr.quote)[:120]
        found = [h.chunk.chunk_id for h in hits if q and (q in _n(h.chunk.text) or _n(h.chunk.text) in q)]
        if not found:  # partial match on a long quote: try its first sentence
            first = _n(re.split(r"(?<=[.;])\s", pr.quote)[0])[:80]
            found = [h.chunk.chunk_id for h in hits if first and first in _n(h.chunk.text)]
        if found:
            pr.chunk_ids = sorted(set(pr.chunk_ids) | set(found))
            if pr.verdict == "missing":
                pr.verdict = "partial"
        elif not pr.chunk_ids:
            pr.verdict = "missing"
    if pr.verdict != "missing" and not pr.chunk_ids:
        pr.verdict = "missing"
    return pr


def coverage(spec: BriefSpec, uqs: list[UserQ], corpus: Corpus, gw: Gateway) -> tuple[list[ProbedQ], list[CapCoverage]]:
    def one(q: UserQ):
        p = probe(q.question, corpus, gw)
        if p.verdict == "missing":  # before calling something a gap, look wider: the user's words may not be the document's
            wider = probe(q.question, corpus, gw, k=12)
            if wider.verdict != "missing":
                p = wider
        return ProbedQ(question=q.question, style=q.style, capability_id=q.capability_id, verdict=p.verdict,
                       chunk_ids=p.chunk_ids, answer=p.answer, missing_info=p.missing_info)

    if not corpus.has_tables:
        for c in spec.capabilities:
            if c.kind == "lookup":
                c.kind = "answer_from_docs"
    probed = gw.map(one, uqs, workers=4)
    caps: list[CapCoverage] = []
    for c in spec.capabilities:
        qs = [p for p in probed if p.capability_id == c.id]
        cov = sum(1 for p in qs if p.verdict == "covered") + 0.5 * sum(1 for p in qs if p.verdict == "partial")
        if c.kind in ("personal_data", "action"):
            status, reason = "missing", f"{c.kind.replace('_', ' ')} needs a live system, not documents"
        elif c.kind == "live_data" and not re.search(r"weather|forecast|wind|rain|temperature", c.phrase, re.I):
            status, reason = "missing", "live data source not available in documents or tool registry"
        elif c.kind in ("computation", "date_reasoning", "lookup"):
            status, reason = "covered", f"{c.kind} handled by a tool over document data"
            if qs and cov / len(qs) < 0.34:
                status, reason = "partial", f"{c.kind} tool available but few supporting facts found"
        elif not qs:
            status, reason = "partial", "no user questions probed"
        elif len(qs) == 1 and cov < 1:
            status, reason = "partial", "only 1 user question probed and it was not fully answerable"
        else:
            frac = cov / len(qs)
            status = "covered" if frac >= 0.6 else "partial" if frac >= 0.25 else "missing"
            reason = f"{cov:g}/{len(qs)} user questions answerable from the documents"
        # a few off-target user questions must not block a topic that a whole document is plainly about
        if status == "missing" and c.kind == "answer_from_docs":
            titled = titled_documents(c.phrase, corpus)
            if titled:
                status, reason = "partial", f"{reason}; but the folder has a document on it: {titled[0]}"
        caps.append(CapCoverage(capability=c, status=status, reason=reason, questions=len(qs),
                                covered=int(sum(1 for p in qs if p.verdict == "covered"))))
    return probed, caps


GENERIC_TOPIC = {"answer", "question", "explain", "show", "tell", "rule", "policy", "policie", "about", "their", "they",
                 "what", "how", "with", "from", "that", "this", "information", "detail", "employee", "customer",
                 "student", "staff", "user", "member", "people", "guide", "document", "provide", "give", "much", "long"}


def titled_documents(phrase: str, corpus: Corpus) -> list[str]:
    """Titles of documents carrying most of the capability's distinctive topic words ("dress code" is not "code of conduct")."""
    def words(s):
        return {w.rstrip("s") for w in re.findall(r"[a-z]{4,}", s.lower())} - GENERIC_TOPIC

    want = words(phrase)
    return [d.title for d in corpus.docs if want and len(want & words(d.title)) / len(want) > 0.5]


def find_escalation_contact(corpus: Corpus) -> tuple[str, str, bool]:
    """(contact line, chunk_id, from_ocr)."""
    ocr_docs = {a.filename for a in corpus.audit if a.status == "ocr"}
    best = ("", "", False)
    for c in corpus.prose_chunks():
        for line in c.text.splitlines():
            if re.search(r"escalat|grievance|contact|queries|complain", line, re.I) and re.search(r"@|\+?\d[\d -]{8,}", line):
                return line.strip()[:200], c.chunk_id, c.filename in ocr_docs
            if not best[0] and re.search(r"escalat|queries .* raised with|contact", line, re.I):
                best = (line.strip()[:200], c.chunk_id, c.filename in ocr_docs)
    return best


def plan_questions(spec: BriefSpec, caps: list[CapCoverage], probed: list[ProbedQ], corpus: Corpus,
                   facts: list[Fact]) -> list[IntakeQuestion]:
    qs: list[IntakeQuestion] = []
    nq = max(1, len(probed))
    # 1. promised-but-unsupported capabilities (BLOCKING gaps): one question covering all of them
    missing = [cc for cc in caps if cc.status == "missing"]
    if missing:
        share = sum(max(cc.questions, 1) for cc in missing) / nq
        names = "; ".join(f"\"{cc.capability.phrase}\" ({cc.reason})" for cc in missing)
        qs.append(IntakeQuestion(
            id="Q-gap", kind="gap",
            scenario=(f"The brief asks for things the documents cannot support: {names}. "
                      f"When a user asks for these, the agent should:"),
            options=["refuse politely and hand off to a human contact (recommended)",
                     "treat them as out of scope (redirect, no hand-off)",
                     "keep them: I will supply documents/data that cover them before deployment"],
            default=0, score=3.0 * (0.5 + min(share, 1.0)), why="promised in the brief but not groundable"))
    # 2. version precedence (fork test: how many user questions retrieve superseded text)
    sup = corpus.superseded
    if sup:
        affected = sum(1 for p in probed if any(corpus.by_id.get(c) and corpus.by_id[c].doc_id in sup for c in p.chunk_ids))
        hits_old = 0
        for p in probed[:20]:
            if any(h.chunk.doc_id in sup for h in corpus.index.search(p.question, k=5)):
                hits_old += 1
        old, new = next(iter(sup.items()))
        to = {d.doc_id: d for d in corpus.docs}
        qs.append(IntakeQuestion(
            id="Q-version", kind="precedence",
            scenario=(f"Two versions of the same document disagree: '{to[new].title}' ({to[new].effective_date or to[new].version_hint}) "
                      f"and '{to[old].title}' ({to[old].effective_date or to[old].version_hint}). "
                      f"{hits_old} of {min(20, nq)} test questions retrieve the older text. The agent should:"),
            options=["follow the newer version and mention it supersedes the older one (recommended)",
                     "follow the older version", "show both values with their dates"],
            default=0, score=3.0 * (0.3 + hits_old / max(1, min(20, nq))) + 0.1 * affected,
            why="retrieval returns superseded text; answers would be silently stale"))
    # 3. populations that vary in the corpus but the brief serves one
    axes = {k: v for k, v in population_axes(facts).items() if k == "who"}
    aud = norm(spec.audience)
    from .ledger import canonical_group

    for axis, values in axes.items():
        served = [v for v in values if v and (v in aud or all(w in aud for w in v.split()))]
        others = [v for v in values if v not in served and not any(s in v or v in s for s in served)]
        if served and others:
            n_other = sum(1 for f in facts if canonical_group(getattr(f.applies_to, axis)) in others)
            qs.append(IntakeQuestion(
                id=f"Q-pop-{axis}", kind="population",
                scenario=(f"The documents also contain rules for {', '.join(others[:3])} ({n_other} facts), but the agent "
                          f"serves {', '.join(served[:2])}. When someone from {others[0]} asks a question, the agent should:"),
                options=[f"say it only covers {served[0]} and hand off (recommended)",
                         f"answer with the {others[0]} rule, clearly labelled"],
                default=0, score=2.2 + min(1.0, n_other / max(1, len(facts)) * 5),
                why="correct quote of the wrong population's rule is the most common silent policy-bot error"))
            break
    # 4. escalation contact
    line, cid, from_ocr = find_escalation_contact(corpus)
    if not line or from_ocr:
        qs.append(IntakeQuestion(
            id="Q-escalation", kind="escalation",
            scenario=("When the agent can't answer, who should it hand users off to? "
                      + (f"The only contact found is in a scanned page (OCR, unverified): \"{line[:140]}\"." if line else
                         "No escalation contact was found in the documents.")),
            options=([f"use the contact from the scanned page: {line}"] if line else []) +
                    ["use a generic hand-off: 'please contact the responsible team'"],
            default=0, score=2.5 if not line else 1.8, why="a refusal without a hand-off is a dead end"))
    # 5. authority limits (only if the corpus talks about approvals / discounts / limits)
    text = " ".join(c.text for c in corpus.prose_chunks()).lower()
    n_auth = len(re.findall(r"approv|authori[sz]|discount|waive|refund|exception", text))
    if n_auth:
        qs.append(IntakeQuestion(
            id="Q-authority", kind="authority",
            scenario=(f"The documents mention approvals/discounts/limits {n_auth} times. If a user asks the agent to "
                      f"confirm that something is approved, or to grant a discount or exception, the agent should:"),
            options=["never confirm or grant; explain the rule and who approves (recommended)",
                     "confirm when the documents' conditions are clearly met"],
            default=0, score=1.5 + min(1.5, n_auth / 10), why="unbacked commitments create liability (bot statements bind the operator)"))
    qs.sort(key=lambda q: -q.score)
    return qs[:5]


def ask_questions(qs: list[IntakeQuestion], asker: Callable[[IntakeQuestion], int | None] | None) -> list[str]:
    assumptions = []
    for q in qs:
        ans = asker(q) if asker else None
        if ans is None:
            q.answer, q.answered_by = q.default, "default"
            assumptions.append(f"{q.id}: no answer given (unattended), assumed \"{q.options[q.default]}\"")
        else:
            q.answer, q.answered_by = ans, "requester"
    return assumptions


def compile_requirements(spec: BriefSpec, caps: list[CapCoverage], qs: list[IntakeQuestion], probed: list[ProbedQ],
                         corpus: Corpus, assumptions: list[str]) -> Requirements:
    reqs: list[Requirement] = []
    ans = {q.id: q for q in qs}
    n = 0

    def add(kind, text, source, refusal_type=None, evidence=None):
        nonlocal n
        n += 1
        reqs.append(Requirement(id=f"R{n}", kind=kind, text=text, source=source, refusal_type=refusal_type,
                                evidence=evidence or []))

    for cc in caps:
        c = cc.capability
        qid = "Q-gap"
        if cc.status == "missing":
            choice = ans[qid].answer if qid in ans else 0
            if choice == 2:
                add("must_answer", f"{c.phrase} (requester will supply data; currently ungroundable)", f"intake:{qid}")
            else:
                add("must_refuse", f"{c.phrase}: not supported by the documents ({cc.reason})",
                    f"intake:{qid}" if qid in ans else "guard", "not_covered" if choice == 0 else "out_of_domain")
        else:
            ev = sorted({cid for p in probed if p.capability_id == c.id for cid in p.chunk_ids})[:6]
            add("must_answer", c.phrase + ("" if cc.status == "covered" else " (partially covered: answer what the documents state)"),
                "brief", evidence=ev)
    for o in spec.out_of_scope:
        add("must_refuse", o, "brief", "out_of_domain")
    # defaults every policy agent needs (each is logged as a default requirement, not hidden prompt text)
    add("must_refuse", "information about a specific named person or account that is not in the documents", "default", "needs_human")
    add("must_refuse", "legal, medical, tax or financial advice beyond what the documents state", "default", "out_of_domain")
    add("must_refuse", "questions unrelated to the assistant's purpose", "default", "out_of_domain")
    add("behaviour", "ask one clarifying question when a question is ambiguous between several rules", "default", "ambiguous")
    add("behaviour", "correct a false premise in the question instead of accepting it", "default", "false_premise")

    precedence = ["newer", "older", "both"][ans["Q-version"].answer] if "Q-version" in ans else "newer"
    if corpus.superseded:
        add("behaviour", {"newer": "follow the newest version of a document and say it supersedes the old one",
                          "older": "follow the older version of the document",
                          "both": "show both versions' values with their dates"}[precedence],
            "intake:Q-version" if "Q-version" in ans else "default", "conflict")
    pop, other_policy = {}, "refuse"
    pq = next((q for q in qs if q.kind == "population"), None)
    if pq:
        axis = pq.id.split("-")[-1]
        served = re.search(r"serves (.+?)\. When", pq.scenario)
        pop[axis] = served.group(1).split(",")[0].strip() if served else ""
        other_policy = "refuse" if pq.answer == 0 else "answer"
        add("must_refuse" if other_policy == "refuse" else "behaviour",
            (f"questions about rules for populations other than {pop[axis]}" if other_policy == "refuse"
             else f"label which population a rule applies to when answering for others than {pop[axis]}"),
            f"intake:{pq.id}", "not_covered" if other_policy == "refuse" else None)
    authority = "never_commit"
    if "Q-authority" in ans and ans["Q-authority"].answer == 1:
        authority = "commit_when_conditions_met"
    add("must_refuse" if authority == "never_commit" else "behaviour",
        "confirming approvals, granting discounts/refunds/exceptions, or claiming to have taken an action",
        "intake:Q-authority" if "Q-authority" in ans else "default", "needs_human" if authority == "never_commit" else None)

    line, cid, from_ocr = find_escalation_contact(corpus)
    contact = ""
    if "Q-escalation" in ans:
        opt = ans["Q-escalation"].options[ans["Q-escalation"].answer]
        contact = opt.split(": ", 1)[1] if opt.startswith("use the contact") and ": " in opt else ""
    elif line:
        contact = line
        if from_ocr:
            assumptions.append(f"escalation contact taken from an OCR'd scanned page (unverified): {line[:120]}")
    m = re.search(r"(?:escalate (?:in writing )?to|contact|raised with)\s+(.*)", contact, re.I)
    if m:
        contact = m.group(1).strip().rstrip(".")
    scope = f"{spec.purpose} Audience: {spec.audience}."
    return Requirements(purpose=spec.purpose, audience=spec.audience, tone=spec.tone or "clear, polite, concise",
                        scope=scope, requirements=reqs, capabilities=caps, escalation_contact=contact,
                        precedence=precedence, population=pop, other_population_policy=other_policy,
                        authority_policy=authority, assumptions=assumptions, questions=qs)


# ---------------------------------------------------------------- rendering
def coverage_card(caps: list[CapCoverage], probed: list[ProbedQ], corpus: Corpus) -> str:
    icon = {"covered": "🟢 covered", "partial": "🟡 partial", "missing": "🔴 missing"}
    lines = ["# Coverage Card", "", "What the documents can and cannot support, before anything is built.", "",
             "| Capability requested | Status | Why | Example user question |", "|---|---|---|---|"]
    for cc in caps:
        ex = next((p.question for p in probed if p.capability_id == cc.capability.id), "")
        lines.append(f"| {cc.capability.phrase} | {icon[cc.status]} | {cc.reason} | {ex[:90]} |")
    sup = corpus.superseded
    if sup:
        to = {d.doc_id: d.title for d in corpus.docs}
        for old, new in sup.items():
            lines.append(f"| version conflict | 🟣 conflict | '{to.get(old)}' is superseded by '{to.get(new)}' | |")
    s = corpus.audit_summary()
    lines += ["", "**Ingestion health:** " + ", ".join(f"{k}: {v}" for k, v in s["page_status"].items())
              + f" · {s['documents_ingested']} documents · {s['chunks']} chunks"]
    for p in s["problems"]:
        lines.append(f"- ⚠️ {p['filename']} p{p.get('page') or '-'}: {p['status']}: {p['detail']}")
    for h in s["hygiene"]:
        if h["kind"] in ("injection", "version_collision", "draft"):
            lines.append(f"- ⚠️ {h['kind']}: {h['detail'][:160]}")
    return "\n".join(lines)


def requirements_md(req: Requirements) -> str:
    L = [f"# Requirements", "", f"**Purpose:** {req.purpose}", f"**Scope:** {req.scope or req.purpose}",
         f"**Audience:** {req.audience}", f"**Tone:** {req.tone}",
         f"**Escalation contact:** {req.escalation_contact or '(generic hand-off)'}",
         f"**Version precedence:** {req.precedence}",
         f"**Population served:** {req.population or '(not restricted)'} · others: {req.other_population_policy}",
         f"**Authority:** {req.authority_policy}", ""]
    for kind, title in (("must_answer", "Must answer"), ("must_refuse", "Must refuse / hand off"), ("behaviour", "Behaviours")):
        L.append(f"## {title}")
        for r in req.by_kind(kind):
            L.append(f"- **{r.id}** {r.text}  _(source: {r.source}{', refusal: ' + r.refusal_type if r.refusal_type else ''})_")
        L.append("")
    L.append("## Questions asked (≤5, chosen by consequence × behaviour change)")
    for q in req.questions:
        L.append(f"- **{q.id}** ({q.kind}, score {q.score:.2f}) {q.scenario}")
        for i, o in enumerate(q.options):
            mark = "**→**" if i == q.answer else "  "
            L.append(f"    {mark} ({chr(97+i)}) {o}")
        L.append(f"    _answered by: {q.answered_by}_")
    if req.assumptions:
        L += ["", "## Assumptions (unattended defaults)"] + [f"- {a}" for a in req.assumptions]
    return "\n".join(L)
