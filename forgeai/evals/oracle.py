"""Policy-as-Oracle: threshold/eligibility clauses become executable rules; code computes the gold verdict.

rule text -> {variable, operator, threshold, consequence, question template} (structured by the builder model,
then validated: the threshold must be the number in the clause and the operator must agree with the clause wording)
-> cases on both sides of the threshold whose correct yes/no is computed by code, never by an LLM.
These cases join the eval set (dev/sealed), so the optimizer can learn to apply rules at the boundary; Mirror
Questions stays a held-out relational check."""
from __future__ import annotations

import operator as op
import re

from pydantic import BaseModel

from ..corpus import Corpus
from ..gateway.llm import Gateway
from ..ledger import Fact
from ..prompts import P
from ..textutil import numbers
from ..trials.mirror import extract_rules
from .schema import EvalCase

OPS = {">=": op.ge, ">": op.gt, "<=": op.le, "<": op.lt}
KIND_OPS = {"min_incl": {">="}, "min_excl": {">"}, "max_incl": {"<=", "<"}}


class StructRule(BaseModel):
    variable: str
    operator: str
    threshold: str
    unit: str = ""
    consequence: str
    question_template: str


def oracle_cases(facts: list[Fact], corpus: Corpus, gw: Gateway, limit: int = 4, start_id: int = 700) -> tuple[list[EvalCase], list[dict]]:
    cases, tables = [], []
    n = start_id
    for f, kind, thr, unit in extract_rules(facts, corpus, limit * 2):
        sys, user = P("evalgen/structure_rule", rule=f.statement + (f" ({f.condition})" if f.condition else ""))
        try:
            r = gw.json("builder", sys, user, StructRule, stage="oracle", max_tokens=300)
        except Exception:
            continue
        r.operator = r.operator.strip()
        t = r.threshold.replace(",", "").strip()
        # validation: the structured rule must match the clause, otherwise it is discarded (wrong oracle = wrong gold)
        if r.operator not in OPS or t != thr or r.operator not in KIND_OPS.get(kind, set()) or "{X}" not in r.question_template:
            tables.append({"rule": f.statement, "status": "rejected: structured form disagrees with the clause",
                           "structured": r.model_dump()})
            continue
        x = float(t)
        step = 1 if x >= 2 else 0.5
        fmt = lambda v: str(int(v)) if v == int(v) else str(v)
        probes = sorted({x - step, x, x + step})
        rows = []
        for v in probes:
            holds = OPS[r.operator](v, x)
            q = r.question_template.replace("{X}", fmt(v))
            n += 1
            cases.append(EvalCase(id=f"ORAC-{n:03d}", category="policy_oracle", question=q, expected="answer",
                                  expected_chunks=[f.chunk_id], expected_docs=[f.doc_id], topic=f"oracle:{f.chunk_id}",
                                  gold_answer=f"{r.variable} = {fmt(v)} {r.unit}; rule: {r.variable} {r.operator} {t} -> {r.consequence}: "
                                              f"{'YES' if holds else 'NO'}",
                                  notes=f"expected_verdict={'yes' if holds else 'no'}", provenance=f"policy_oracle:{f.fact_id}"))
            rows.append({"value": fmt(v), "condition_holds": holds, "gold": "yes" if holds else "no"})
        tables.append({"rule": f.statement, "status": "compiled", "structured": r.model_dump(), "table": rows})
        if len([t_ for t_ in tables if t_["status"] == "compiled"]) >= limit:
            break
    return cases, tables


def oracle_md(tables: list[dict]) -> str:
    L = ["# Policy-as-Oracle", "", "Threshold rules compiled into executable decision tables. Gold verdicts for these test cases are computed by code.", ""]
    for t in tables:
        L.append(f"- **{t['status']}**: {t['rule'][:140]}")
        if t["status"] == "compiled":
            s = t["structured"]
            L.append(f"  - `{s['variable']} {s['operator']} {s['threshold']} {s['unit']}` → {s['consequence']}")
            L.append("  - " + " · ".join(f"{r['value']}: {r['gold']}" for r in t["table"]))
    return "\n".join(L)
