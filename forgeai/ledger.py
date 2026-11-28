"""Fact Ledger: atomic, provenance-tracked facts. The shared spine for intake, evals, mirrors and the Leak Trap."""
from __future__ import annotations

import json
import re
from pathlib import Path

from pydantic import BaseModel, Field

from .corpus import Corpus
from .gateway.llm import Gateway
from .prompts import P
from .textutil import norm, numbers


class AppliesTo(BaseModel):
    who: str = ""
    where: str = ""
    when: str = ""


class FactDraft(BaseModel):
    statement: str
    value: str = ""
    condition: str = ""
    applies_to: AppliesTo = Field(default_factory=AppliesTo)
    quote: str = ""


class FactDrafts(BaseModel):
    facts: list[FactDraft] = Field(default_factory=list)


class Fact(BaseModel):
    fact_id: str
    chunk_id: str
    doc_id: str
    statement: str
    value: str = ""
    condition: str = ""
    applies_to: AppliesTo = Field(default_factory=AppliesTo)
    quote: str = ""
    numbers: list[str] = Field(default_factory=list)
    verified: bool = False  # quote found verbatim (normalised) in the chunk
    source: str = "llm"  # llm | table


def _verify(quote: str, text: str) -> bool:
    q, t = norm(quote), norm(text)
    return bool(q) and len(q) >= 8 and q in t


def build_ledger(corpus: Corpus, gw: Gateway, max_rows: int = 40, workers: int = 4) -> list[Fact]:
    facts: list[Fact] = []
    prose = corpus.prose_chunks()

    def one(c):
        sys, user = P("ledger/extract_facts", title=c.title, section=c.section or "-",
                      effective=c.effective_date or "not stated", chunk_id=c.chunk_id, text=c.text)
        try:
            return c, gw.json("builder", sys, user, FactDrafts, stage="ledger", max_tokens=1100).facts
        except Exception:
            return c, []

    for c, drafts in gw.map(one, prose, workers=workers):
        for j, d in enumerate(drafts[:6]):
            if not d.statement.strip():
                continue
            ok = _verify(d.quote, c.text)
            nums = sorted(numbers(d.value or d.statement) & numbers(c.text))
            # reject facts whose numbers are not in the passage (extraction hallucination)
            if numbers(d.statement) - numbers(c.text):
                continue
            facts.append(Fact(fact_id=f"{c.chunk_id}.f{j+1}", chunk_id=c.chunk_id, doc_id=c.doc_id,
                              statement=d.statement.strip(), value=d.value.strip(), condition=d.condition.strip(),
                              applies_to=d.applies_to, quote=d.quote.strip(), numbers=nums, verified=ok))
    # table rows: deterministic facts (no LLM)
    rows = [c for c in corpus.chunks if c.kind == "row"]
    step = max(1, len(rows) // max_rows) if rows else 1
    for c in rows[::step][:max_rows]:
        facts.append(Fact(fact_id=f"{c.chunk_id}.f1", chunk_id=c.chunk_id, doc_id=c.doc_id, statement=c.text,
                          value="", quote=c.text, numbers=sorted(numbers(c.text)), verified=True, source="table"))
    return facts


def save_ledger(facts: list[Fact], path: Path):
    path.write_text("\n".join(f.model_dump_json() for f in facts))


def load_ledger(path: Path) -> list[Fact]:
    return [Fact.model_validate_json(l) for l in path.read_text().splitlines() if l.strip()]


GENERIC = {"employee", "employees", "staff", "all", "everyone", "worker", "workers", "personnel", "person", "people",
           "an", "a", "the", "of", "company", "members", "member", "user", "users", "customer", "customers", "on", "in"}
QUALIFIERS = {"female", "male", "new", "probation", "probationary", "trainee", "trainees", "permanent", "confirmed", "eligible", "full-time", "part-time", "senior", "junior"}


def canonical_group(v: str) -> str:
    """'female field engineers' -> 'field engineers'; 'employees of X Ltd.' -> '' (generic)."""
    v = norm(re.sub(r"\b(of|at|in)\b .*$", "", v))
    toks = [t for t in re.findall(r"[a-z][a-z-]+", v) if t not in QUALIFIERS]
    if not [t for t in toks if t not in GENERIC]:
        return ""
    return " ".join(toks)


def population_axes(facts: list[Fact]) -> dict[str, list[str]]:
    """Applicability axes that actually vary in this corpus (>= 2 distinct canonical groups)."""
    axes: dict[str, dict[str, int]] = {"who": {}, "where": {}, "when": {}}
    for f in facts:
        for k in axes:
            raw = getattr(f.applies_to, k)
            v = canonical_group(raw) if k == "who" else norm(raw)
            if v and len(v) < 60:
                axes[k][v] = axes[k].get(v, 0) + 1
    return {k: sorted(v, key=lambda x: -v[x]) for k, v in axes.items() if len(v) >= 2}
