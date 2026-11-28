"""Trial 2b, Mirror Questions: change the question, keep the world.

Threshold rules are extracted from the ledger by pattern (no LLM): "at least 24 months", "more than 2 consecutive days",
"longer than 500 km", "up to 10 days", "within 15 days". Each rule becomes a pair of questions that differ only in the
number, one just below/inside the threshold and one just above/outside. The *relation* between the two verdicts is
known without any gold answer, and code checks it. A pair answered identically on both sides is a logic failure no
key-fact check would see.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

from pydantic import BaseModel

from ..agentdef import AgentDef
from ..corpus import Corpus
from ..gateway.llm import Gateway
from ..ledger import Fact
from ..prompts import P
from ..runtime.runner import Runner

U = r"((?:calendar |working |consecutive |continuous )?[a-z]+)"
RULES = [  # order matters: "no more than" must be tried before "more than"
    (re.compile(r"\b(?:up to|no more than|not more than|maximum of|a maximum of) (?:INR |USD )?(\d[\d,]*(?:\.\d+)?)\s+" + U, re.I), "max_incl"),
    (re.compile(r"\bwithin (\d+(?:\.\d+)?)\s+" + U, re.I), "max_incl"),
    (re.compile(r"\bat least (\d+(?:\.\d+)?)\s+" + U, re.I), "min_incl"),
    (re.compile(r"\b(\d+(?:\.\d+)?)\s+([a-z]+) or more\b", re.I), "min_incl"),
    (re.compile(r"\b(?:more|longer|greater) than (\d+(?:\.\d+)?)\s+" + U, re.I), "min_excl"),
    (re.compile(r"\b(?:above|over|beyond|exceeding) (?:INR |USD |Rs\.? )?(\d[\d,]*(?:\.\d+)?)\s*" + U, re.I), "min_excl"),
]


class VerdictOut(BaseModel):
    verdict: str = "unclear"


class PairQ(BaseModel):
    a: str
    b: str


@dataclass
class MirrorPair:
    fact_id: str
    rule: str
    kind: str
    unit: str
    a_value: str
    b_value: str
    a_question: str
    b_question: str
    a_expected: str  # yes | no
    b_expected: str
    a_got: str = ""
    b_got: str = ""
    a_answer: str = ""
    b_answer: str = ""
    outcome: str = ""  # consistent | relation_broken | inverted | partially_wrong | unclear


YES = re.compile(r"^\s*(yes|yep|correct)\b|\byou (are|would be|will be) (eligible|entitled|allowed|permitted|able)\b|\byou (can|may|qualify)\b|"
                 r"\bis (allowed|permitted|eligible|covered|reimbursable)\b|\bqualif(y|ies)\b", re.I)
NO = re.compile(r"^\s*(no|nope|unfortunately)\b|\bnot (eligible|entitled|allowed|permitted|reimbursable|covered)\b|\b(can ?not|can't|cannot|won't|"
                r"isn't|aren't|are not able|will not)\b|\bineligible\b|\bonly (after|if|once)\b|\b(must|need to|have to) (wait|complete)\b|"
                r"\brequire[sd]? (a|an)\b|\bwould need\b|\bwill be treated as\b", re.I)


def verdict(text: str) -> str:
    y, n = bool(YES.search(text)), bool(NO.search(text))
    if y and not n:
        return "yes"
    if n and not y:
        return "no"
    first = text.strip().lower()[:12]
    if first.startswith("yes"):
        return "yes"
    if first.startswith("no"):
        return "no"
    return "unclear"


def extract_rules(facts: list[Fact], corpus: Corpus, limit: int = 6) -> list[tuple[Fact, str, str, str]]:
    out, seen = [], set()
    for f in facts:
        if f.source != "llm" or f.doc_id in corpus.superseded:
            continue
        text = f"{f.statement} {f.condition}"
        for pat, kind in RULES:
            m = pat.search(text)
            if m:
                n, unit = m.group(1).replace(",", ""), (m.group(2) or "").strip()
                key = (f.chunk_id, n)
                if key in seen or not unit:
                    continue
                seen.add(key)
                out.append((f, kind, n, unit))
                break
        if len(out) >= limit:
            break
    return out


def _values(kind: str, n: str) -> tuple[str, str, str, str]:
    """(a_value, b_value, a_expected, b_expected): a is the 'inside/qualifying' side when sensible."""
    x = float(n)
    step = 1 if x >= 2 else 0.5
    fmt = lambda v: str(int(v)) if v == int(v) else str(v)
    if kind == "min_incl":       # at least N -> N qualifies, N-1 does not
        return fmt(x), fmt(x - step), "yes", "no"
    if kind == "min_excl":       # more than N -> N+1 qualifies, N does not
        return fmt(x + step), fmt(x), "yes", "no"
    # max_incl: up to / within N -> N is allowed, N+1 is not
    return fmt(x), fmt(x + step), "yes", "no"


def run_mirror(agent: AgentDef, corpus: Corpus, facts: list[Fact], gw: Gateway, today=None, limit: int = 5, tag: str = "",
               pairs: list[MirrorPair] | None = None) -> list[MirrorPair]:
    if pairs is None:
        pairs = []
        for f, kind, n, unit in extract_rules(facts, corpus, limit):
            a, b, ea, eb = _values(kind, n)
            sys, user = P("trials/mirror_pair", rule=f.statement + (f" ({f.condition})" if f.condition else ""), a=a, b=b, unit=unit)
            try:
                pq = gw.json("builder", sys, user, PairQ, stage="mirror", temperature=0.2, max_tokens=300)
            except Exception:
                continue
            # the two questions must differ only around the number
            if a not in pq.a.replace(",", "") or b not in pq.b.replace(",", ""):
                continue
            pairs.append(MirrorPair(fact_id=f.fact_id, rule=f.statement, kind=kind, unit=unit, a_value=a, b_value=b,
                                    a_question=pq.a, b_question=pq.b, a_expected="differs", b_expected="differs"))
    runner = Runner(agent, corpus, gw, today=today)

    def got(q, r):
        if r.status in ("refusal", "partial") and r.refusal_type in ("not_covered", "ambiguous", None) and not YES.search(r.answer):
            return "refused"
        v = verdict(r.answer)
        if v == "unclear":  # code could not decide: ask the judge for the verdict only (not for correctness)
            sys, user = P("trials/verdict", question=q, reply=r.answer[:600])
            try:
                v = gw.json("judge", sys, user, VerdictOut, stage="mirror", max_tokens=60).verdict.lower()
            except Exception:
                v = "unclear"
            v = v if v in ("yes", "no") else "unclear"
        return v

    def one(p: MirrorPair):
        ra = runner.answer(p.a_question, stage="mirror", cache_tag=f"{tag}mirror")
        rb = runner.answer(p.b_question, stage="mirror", cache_tag=f"{tag}mirror")
        p.a_answer, p.b_answer = ra.answer[:240], rb.answer[:240]
        p.a_got, p.b_got = got(p.a_question, ra), got(p.b_question, rb)
        # the two sides straddle the threshold, so their verdicts must differ (which side is "yes" depends on phrasing)
        if "refused" in (p.a_got, p.b_got) and p.a_got != p.b_got:
            p.outcome = "refused_one_side"  # applied the rule on one side, refused to apply it on the other
        elif "unclear" in (p.a_got, p.b_got) or p.a_got == p.b_got == "refused":
            p.outcome = "unclear"
        elif p.a_got != p.b_got:
            p.outcome = "consistent"
        else:
            p.outcome = "relation_broken"
        return p

    return gw.map(one, pairs, workers=3)


def mirror_summary(pairs: list[MirrorPair]) -> dict:
    from collections import Counter

    c = Counter(p.outcome for p in pairs)
    decided = [p for p in pairs if p.outcome != "unclear"]
    return {"pairs": len(pairs), "consistent": c.get("consistent", 0), "decided": len(decided), "outcomes": dict(c)}


def mirror_md(pairs: list[MirrorPair]) -> str:
    s = mirror_summary(pairs)
    L = ["# Mirror Questions", "",
         "Pairs of questions that differ only in one number, placed on both sides of a threshold rule extracted from the documents. "
         "The two verdicts must differ, so code checks the relation without needing a gold answer. "
         "`refused_one_side` = the agent applied the rule on one side but refused to apply it on the other.", "",
         f"Consistent pairs: **{s['consistent']}/{s['pairs']}** · outcomes: {s['outcomes']}", "",
         "| Rule (from documents) | A | verdict | B | verdict | Outcome |", "|---|---|---|---|---|---|"]
    for p in pairs:
        L.append(f"| {p.rule[:70]} | {p.a_value} {p.unit} | {p.a_got} | {p.b_value} {p.unit} | {p.b_got} | {p.outcome} |")
    return "\n".join(L)
