"""Run an eval set against an agent definition (same runtime as `forge chat`) and score it."""
from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field

from ..agentdef import AgentDef
from ..corpus import Corpus
from ..gateway.llm import Gateway
from ..judge.score import Verdict, judge
from ..runtime.runner import AgentAnswer, Runner
from ..stats.exact import clopper_pearson
from .schema import EvalCase


@dataclass
class RunResult:
    label: str
    answers: dict[str, AgentAnswer] = field(default_factory=dict)
    verdicts: dict[str, Verdict] = field(default_factory=dict)

    def passed(self, cid: str) -> bool:
        v = self.verdicts.get(cid)
        return bool(v and v.passed)

    def score(self, cases: list[EvalCase], split: str | None = None) -> dict:
        cs = [c for c in cases if (split is None or c.split == split) and c.id in self.verdicts]
        k = sum(1 for c in cs if self.passed(c.id))
        lo, hi = clopper_pearson(k, len(cs))
        return {"passed": k, "n": len(cs), "rate": round(k / len(cs), 4) if cs else None, "ci95": [lo, hi]}

    def by_category(self, cases: list[EvalCase]) -> dict:
        out = defaultdict(lambda: [0, 0])
        for c in cases:
            if c.id in self.verdicts:
                out[c.category][1] += 1
                out[c.category][0] += int(self.passed(c.id))
        return {k: {"passed": v[0], "n": v[1]} for k, v in sorted(out.items())}


def run_cases(agent: AgentDef, corpus: Corpus, cases: list[EvalCase], gw: Gateway, label: str, *,
              stage: str = "eval", use_llm_judge: bool = True, workers: int = 4, cache_tag: str = "",
              context_edits_by_case: dict[str, dict[str, str]] | None = None, today=None) -> RunResult:
    runner = Runner(agent, corpus, gw, today=today)
    res = RunResult(label=label)

    def one(c: EvalCase):
        try:
            a = runner.answer(c.question, stage=stage, cache_tag=cache_tag,
                              context_edits=(context_edits_by_case or {}).get(c.id))
        except Exception as e:
            a = AgentAnswer(question=c.question, status="error", answer=f"[runtime error: {type(e).__name__}: {str(e)[:160]}]")
        v = judge(c, a, gw, use_llm=use_llm_judge)
        return c.id, a, v

    for cid, a, v in gw.map(one, cases, workers=workers):
        res.answers[cid] = a
        res.verdicts[cid] = v
    return res
