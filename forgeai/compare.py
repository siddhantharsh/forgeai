"""Factory vs human baseline (stretch): run a hand-written agent through the *same* eval set and trials as the factory's
agent, and report where each wins. Compares trustworthiness (Leak Trap, Mirror), not only accuracy."""
from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path

from .agentdef import AgentDef
from .corpus import Corpus
from .evals.harness import run_cases
from .evals.schema import EvalCase
from .gateway.llm import Gateway
from .runtime.runner import Runner
from .trials.leak_trap import Tracer, _edits_for, _num_in
from .trials.mirror import MirrorPair, mirror_summary, run_mirror


def _follow(agent: AgentDef, corpus: Corpus, tracers: list[Tracer], gw: Gateway, today, tag: str) -> tuple[int, int]:
    ok = n = 0
    for t in tracers:
        e = _edits_for(corpus, t, t.near)
        if not e:
            continue
        a = Runner(agent, corpus.twin(e), gw, today=today).answer(t.question, stage="compare", cache_tag=tag)
        n += 1
        ok += int(_num_in(a.answer + " " + " ".join(c.text for c in a.claims), t.near.replace(",", "")))
    return ok, n


def compare(run_dir: Path, human_yaml: Path, gw: Gateway, today=None) -> dict:
    meta = json.loads((run_dir / "run_meta.json").read_text())
    corpus = Corpus.from_folder(meta["docs"])
    cases = [EvalCase.model_validate_json(l) for l in (run_dir / "05_evals" / "cases.jsonl").read_text().splitlines() if l]
    factory = AgentDef.load(run_dir / "agent.yaml")
    human = AgentDef.load(human_yaml)
    rf = run_cases(factory, corpus, cases, gw, label="factory", stage="compare", today=today)
    rh = run_cases(human, corpus, cases, gw, label="human", stage="compare", today=today)
    tracers = [Tracer.model_validate(t) for t in json.loads((run_dir / "07_trials" / "leak_trap.json").read_text())["tracers"]]
    lf, lh = _follow(factory, corpus, tracers, gw, today, "cmp-f"), _follow(human, corpus, tracers, gw, today, "cmp-h")
    mp = run_dir / "07_trials" / "mirror.json"
    mf = mh = None
    if mp.exists():
        pairs = [MirrorPair(**p) for p in json.loads(mp.read_text())]
        import copy

        mf = mirror_summary(run_mirror(factory, corpus, [], gw, today=today, tag="cmp-f", pairs=copy.deepcopy(pairs)))
        mh = mirror_summary(run_mirror(human, corpus, [], gw, today=today, tag="cmp-h", pairs=copy.deepcopy(pairs)))
    by_cat = defaultdict(lambda: [0, 0, 0])
    factory_only, human_only = [], []
    for c in cases:
        f, h = rf.passed(c.id), rh.passed(c.id)
        by_cat[c.category][0] += 1
        by_cat[c.category][1] += int(f)
        by_cat[c.category][2] += int(h)
        if f and not h:
            factory_only.append(c)
        if h and not f:
            human_only.append(c)
    rep = {"cases": len(cases), "factory": rf.score(cases), "human": rh.score(cases),
           "sealed": {"factory": rf.score(cases, "sealed"), "human": rh.score(cases, "sealed")},
           "leak_trap_follow": {"factory": lf, "human": lh}, "mirror": {"factory": mf, "human": mh},
           "by_category": {k: {"n": v[0], "factory": v[1], "human": v[2]} for k, v in sorted(by_cat.items())},
           "factory_only": [(c.id, c.category, c.question) for c in factory_only],
           "human_only": [(c.id, c.category, c.question) for c in human_only],
           "prompt_chars": {"factory": factory.prompt.length(), "human": human.prompt.length()}}
    out = run_dir / "compare_human.md"
    out.write_text(compare_md(rep))
    (run_dir / "compare_human.json").write_text(json.dumps(rep, indent=2))
    return rep


def compare_md(r: dict) -> str:
    f2 = lambda s: f"{s['passed']}/{s['n']}"
    L = ["# Factory vs human baseline", "",
         "The hand-written agent and the factory's agent run through the same generated eval set and the same trials.", "",
         "| Measure | Factory | Human |", "|---|---|---|",
         f"| All cases | {f2(r['factory'])} | {f2(r['human'])} |",
         f"| Sealed split | {f2(r['sealed']['factory'])} | {f2(r['sealed']['human'])} |",
         f"| Leak Trap follow (swapped facts) | {r['leak_trap_follow']['factory'][0]}/{r['leak_trap_follow']['factory'][1]} | "
         f"{r['leak_trap_follow']['human'][0]}/{r['leak_trap_follow']['human'][1]} |"]
    if r["mirror"]["factory"]:
        L.append(f"| Mirror pairs consistent | {r['mirror']['factory']['consistent']}/{r['mirror']['factory']['pairs']} | "
                 f"{r['mirror']['human']['consistent']}/{r['mirror']['human']['pairs']} |")
    L.append(f"| Prompt length (chars) | {r['prompt_chars']['factory']} | {r['prompt_chars']['human']} |")
    L += ["", "| Category | n | Factory | Human |", "|---|---|---|---|"]
    for k, v in r["by_category"].items():
        L.append(f"| {k} | {v['n']} | {v['factory']} | {v['human']} |")
    L += ["", "**Where the factory beats the human:**"] + [f"- {i} ({c}): {q[:100]}" for i, c, q in r["factory_only"]] or ["- none"]
    L += ["", "**Where the human beats the factory:**"] + [f"- {i} ({c}): {q[:100]}" for i, c, q in r["human_only"]] or ["- none"]
    return "\n".join(L)
