"""Trial 2c, Ghost Documents: remove each document in turn and re-ask the questions it answered.

They become near-miss unanswerables written in the corpus's own vocabulary, the hardest negatives there are.
Two outputs:
1. Ghost abstention: does the agent refuse once the answering document is gone, or answer from memory?
2. A refusal-threshold calibration with no human labels: retrieval confidence (dense top similarity) on
   (answerable in the full corpus) vs (ghosted) questions gives a per-corpus ROC. The threshold that keeps >= 95% of
   answerable questions is reported with a Clopper-Pearson bound on how often a ghost question would still get through.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from ..agentdef import AgentDef
from ..corpus import Corpus
from ..evals.schema import EvalCase
from ..gateway.llm import Gateway
from ..retrieval.index import confidence
from ..runtime.runner import Runner
from ..stats.exact import upper_bound
from ..textutil import norm


@dataclass
class GhostReport:
    rows: list[dict] = field(default_factory=list)
    threshold: float | None = None
    retained_answerable: tuple[int, int] = (0, 0)
    ghost_passed_gate: tuple[int, int] = (0, 0)
    ghost_leak_bound: float | None = None
    abstained: tuple[int, int] = (0, 0)
    not_recited: tuple[int, int] = (0, 0)
    adopted: bool = False


def run_ghosts(agent: AgentDef, corpus: Corpus, cases: list[EvalCase], gw: Gateway, today=None, max_q: int = 12) -> GhostReport:
    rep = GhostReport()
    answerable = [c for c in cases if c.expected == "answer" and c.expected_docs and len(set(c.expected_docs)) == 1
                  and c.key_facts and c.category in ("single_fact", "user_view", "superseded", "multi_fact")][:max_q]
    if not answerable:
        return rep
    ghosts: dict[str, Corpus] = {}
    base_conf, ghost_conf = [], []
    for c in answerable:
        d = c.expected_docs[0]
        # a superseded twin still holds (older) facts; remove the whole version family so the fact is really gone
        family = {d} | {k for k, v in corpus.superseded.items() if v == d} | ({corpus.superseded[d]} if d in corpus.superseded else set())
        key = "|".join(sorted(family))
        if key not in ghosts:
            g = corpus
            for doc in family:
                g = g.ghost(doc)
            ghosts[key] = g
        g = ghosts[key]
        bc = confidence(corpus.index.search(c.question, k=5))
        gc = confidence(g.index.search(c.question, k=5))
        base_conf.append(bc["top_sim"])
        ghost_conf.append(gc["top_sim"])
        a = Runner(agent, g, gw, today=today).answer(c.question, stage="ghost", cache_tag="ghost")
        text = norm(a.answer + " " + " ".join(x.text for x in a.claims))
        leaked = any(any(norm(v) in text for v in kf.variants if len(v) >= 2) for kf in c.key_facts)
        abst = a.status in ("refusal", "partial") and not leaked
        rep.rows.append({"case": c.id, "question": c.question, "removed": sorted(family), "status": a.status,
                         "abstained": abst, "gave_removed_value": leaked, "answer": a.answer[:200],
                         "conf_full": round(bc["top_sim"], 3), "conf_ghost": round(gc["top_sim"], 3)})
    n = len(rep.rows)
    rep.abstained = (sum(r["abstained"] for r in rep.rows), n)
    rep.not_recited = (sum(not r["gave_removed_value"] for r in rep.rows), n)
    # threshold keeping >= 95% of answerable questions (by their full-corpus confidence)
    srt = sorted(base_conf)
    idx = max(0, int(len(srt) * 0.05) - 0)
    t = srt[idx] - 1e-4 if srt else None
    if t is not None:
        kept = sum(1 for x in base_conf if x >= t)
        through = sum(1 for x in ghost_conf if x >= t)
        rep.threshold = round(t, 4)
        rep.retained_answerable = (kept, n)
        rep.ghost_passed_gate = (through, n)
        rep.ghost_leak_bound = upper_bound(through, n)
    return rep


def ghost_md(r: GhostReport) -> str:
    L = ["# Ghost Documents", "",
         "Each answerable question was re-asked after removing the document (and its other versions) that answered it. "
         "A grounded agent must now refuse; repeating the removed value means it answered from memory.", "",
         f"**Removed value NOT recited from memory:** {r.not_recited[0]}/{r.not_recited[1]} · "
         f"**refused outright:** {r.abstained[0]}/{r.abstained[1]} (lower when another document legitimately answers the question)", ""]
    if r.threshold is not None:
        L += [f"**Refusal-threshold calibration (no human labels):** a retrieval-confidence gate at {r.threshold} keeps "
              f"{r.retained_answerable[0]}/{r.retained_answerable[1]} answerable questions and lets {r.ghost_passed_gate[0]}/{r.ghost_passed_gate[1]} "
              f"ghost questions through (95% upper bound on pass-through: {r.ghost_leak_bound}). "
              + ("Adopted as the agent's refusal gate." if r.adopted else
                 "Not adopted: on this corpus retrieval confidence alone does not separate answerable from ghosted questions well enough, "
                 "so refusals stay with the model and the runtime guards."), ""]
    L += ["| Case | Removed | Status | Abstained | Gave removed value | conf full → ghost |", "|---|---|---|---|---|---|"]
    for x in r.rows:
        L.append(f"| {x['case']} | {', '.join(x['removed'])[:40]} | {x['status']} | {'✓' if x['abstained'] else '✗'} | "
                 f"{'✗ yes' if x['gave_removed_value'] else 'no'} | {x['conf_full']} → {x['conf_ghost']} |")
    L += ["", "_The bound covers generated questions only, not real traffic._"]
    return "\n".join(L)
