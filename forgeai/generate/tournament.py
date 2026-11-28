"""Prompt tournament (stretch): candidate system prompts built with different strategies compete on the dev split.
A sham contestant (same length, neutral content) also enters; a candidate wins only if it beats the sham.
The winner's dev score is optimistic (selected on the same cases), so its sealed score is reported next to it."""
from __future__ import annotations

from ..agentdef import AgentDef, Bullet
from ..corpus import Corpus
from ..evals.harness import run_cases
from ..evals.schema import EvalCase
from ..gateway.llm import Gateway
from ..optimize.loop import FILLER
from ..stats.exact import sign_test_one_sided


def minimal(a: AgentDef) -> AgentDef:
    """Fewest rules: keep role, the core evidence/refusal rules and format; drop optional bullets."""
    b = a.copy_with()
    keep = {"role": 1, "scope": 2, "evidence": 3, "refusal": 3, "tools": 2, "format": 1, "tone": 0}
    b.prompt.sections = {s: bl[: keep.get(s, 1)] for s, bl in b.prompt.sections.items() if keep.get(s, 1) > 0}
    return b


def evidence_first(a: AgentDef) -> AgentDef:
    """Evidence and refusal rules first, plus quote-then-answer for numbers."""
    b = a.copy_with()
    order = ["evidence", "refusal", "role", "scope", "tools", "format", "tone"]
    secs = dict(b.prompt.sections)
    secs.setdefault("evidence", []).insert(0, Bullet(id="EVI-0", text="Before answering, find the exact sentence in the passages that answers the question; "
                                                                        "if you cannot find one, refuse instead of guessing.", source="tournament"))
    b.prompt.sections = {k: secs[k] for k in order if k in secs}
    return b


def example_led(a: AgentDef) -> AgentDef:
    """Adds one domain-neutral worked example of a good answer and a good refusal."""
    b = a.copy_with()
    b.prompt.sections.setdefault("format", []).append(Bullet(id="FOR-EX", source="tournament", text=(
        'Example: Q "How long is the warranty?" with passage [P-1] "The warranty lasts 24 months." -> '
        '{"status":"answer","answer":"The warranty lasts 24 months.","claims":[{"text":"The warranty lasts 24 months.","chunk_id":"P-1"}]}. '
        'If no passage answers -> {"status":"refusal","refusal_type":"not_covered","answer":"The documents don\'t cover this."}')))
    return b


def sham(a: AgentDef) -> AgentDef:
    b = a.copy_with()
    n = len(" ".join(x.text for x in b.prompt.all_bullets()).split())
    words = (FILLER + " ") * 30
    b.prompt.sections = {"role": [b.prompt.sections["role"][0]] if b.prompt.sections.get("role") else [],
                         "format": [Bullet(id="FOR-1", text=" ".join(words.split()[: max(10, n - 20)]), source="sham")]}
    return b


def tournament(agent: AgentDef, corpus: Corpus, cases: list[EvalCase], gw: Gateway, today=None, log=print) -> tuple[AgentDef, dict]:
    dev = [c for c in cases if c.split == "dev"]
    sealed = [c for c in cases if c.split == "sealed"]
    entrants = {"generated (v0)": agent, "minimal": minimal(agent), "evidence-first": evidence_first(agent),
                "example-led": example_led(agent), "sham": sham(agent)}
    res = {name: run_cases(a, corpus, dev, gw, label=f"t:{name}", stage="tournament", cache_tag=f"t-{name}", today=today)
           for name, a in entrants.items()}
    scores = {name: r.score(cases, "dev")["passed"] for name, r in res.items()}
    ranked = sorted((n for n in entrants if n != "sham"), key=lambda n: (-scores[n], entrants[n].prompt.length()))
    winner = ranked[0]
    w, s = res[winner], res["sham"]
    wins = sum(1 for c in dev if w.passed(c.id) and not s.passed(c.id))
    losses = sum(1 for c in dev if s.passed(c.id) and not w.passed(c.id))
    p = sign_test_one_sided(wins, losses)
    sealed_w = run_cases(entrants[winner], corpus, sealed, gw, label=f"t:{winner}:sealed", stage="tournament", cache_tag=f"t-{winner}", today=today)
    report = {"dev_scores": scores, "n_dev": len(dev), "winner": winner, "winner_vs_sham": {"wins": wins, "losses": losses, "p_one_sided": p},
              "winner_sealed": sealed_w.score(cases, "sealed"),
              "note": "winner chosen on dev; its dev score is optimistic (winner's curse), sealed score shown for honesty"}
    beats_sham = scores[winner] > scores["sham"]
    chosen = entrants[winner] if beats_sham else agent
    report["chosen"] = winner if beats_sham else "generated (v0) (no candidate beat the sham)"
    log(f"tournament: {scores} → {report['chosen']} (vs sham {wins}-{losses}, p={p})")
    return chosen, report


def tournament_md(r: dict) -> str:
    L = ["# Prompt tournament", "", f"Dev cases: {r['n_dev']}. A sham contestant (same length, neutral content) also entered.", "",
         "| Entrant | Dev passed |", "|---|---|"] + [f"| {k} | {v} |" for k, v in r["dev_scores"].items()]
    L += ["", f"**Winner:** {r['winner']} · vs sham {r['winner_vs_sham']['wins']}-{r['winner_vs_sham']['losses']} "
              f"(p={r['winner_vs_sham']['p_one_sided']}) · sealed {r['winner_sealed']['passed']}/{r['winner_sealed']['n']} · "
              f"**chosen:** {r['chosen']}", "", f"_{r['note']}_"]
    return "\n".join(L)
