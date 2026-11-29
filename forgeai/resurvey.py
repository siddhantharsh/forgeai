"""Regression mode (stretch): documents changed -> re-run the old eval set against the regenerated agent and classify
every break. Expressed as certificate expiry: the old certificate is SURVEY-DUE until the resurvey runs.

Three-way scoring: (old agent, old docs) from the original run, (old agent, new docs), (regenerated agent, new docs).
Each case that passed before and fails now is classified:
  STALE_GOLD  - the expected key value no longer appears anywhere in the new documents (the test is outdated, not the agent)
  ORPHANED    - every document the case was grounded in was removed
  REGRESSION  - the gold value is still in the new documents but the agent now gets it wrong
"""
from __future__ import annotations

import json
from difflib import SequenceMatcher
from pathlib import Path

from .agentdef import AgentDef
from .certificate import folder_hash
from .corpus import Corpus
from .evals.harness import run_cases
from .evals.schema import EvalCase
from .gateway.llm import Gateway
from .textutil import norm, numbers


def successors(old: Corpus, new: Corpus) -> dict[str, str]:
    """old doc_id -> new doc_id for a file that was replaced by a renamed edition (a new month, a new version number)."""
    new_ids, old_ids = {d.doc_id for d in new.docs}, {d.doc_id for d in old.docs}
    out: dict[str, str] = {}
    added = [d for d in new.docs if d.doc_id not in old_ids]
    headings = lambda corpus, doc_id: {c.section for c in corpus.chunks if c.doc_id == doc_id and c.section}
    for d in old.docs:
        if d.doc_id in new_ids:
            continue
        scored = []
        for a in added:
            name = SequenceMatcher(None, d.filename.lower(), a.filename.lower()).ratio()
            h_old, h_new = headings(old, d.doc_id), headings(new, a.doc_id)
            shared = len(h_old & h_new) / len(h_old | h_new) if h_old | h_new else 0.0
            scored.append((max(name, shared), a.doc_id))
        best = max(scored, default=(0, None))
        if best[0] >= 0.7:
            out[d.doc_id] = best[1]
    return out


def diff_corpora(old: Corpus, new: Corpus) -> dict:
    succ = successors(old, new)
    was = {v: k for k, v in succ.items()}  # compare a successor's sections with the edition it replaced

    def key(c):
        return (was.get(c.doc_id, c.doc_id), c.section)

    o = {key(c): c for c in old.chunks if c.kind != "schema"}
    n = {key(c): c for c in new.chunks if c.kind != "schema"}
    changed, added, removed = [], [], []
    for k, c in n.items():
        if k not in o:
            added.append(c.chunk_id)
        elif SequenceMatcher(None, o[k].text, c.text).ratio() < 0.999:
            nums_old, nums_new = numbers(o[k].text), numbers(c.text)
            changed.append({"section": f"{c.title} > {k[1]}", "old": o[k].chunk_id, "new": c.chunk_id,
                            "numbers_removed": sorted(nums_old - nums_new)[:8], "numbers_added": sorted(nums_new - nums_old)[:8]})
    for k, c in o.items():
        if k not in n:
            removed.append(c.chunk_id)
    return {"changed": changed, "added": added, "removed": removed, "successors": succ,
            "docs_added": sorted({d.filename for d in new.docs} - {d.filename for d in old.docs}),
            "docs_removed": sorted({d.filename for d in old.docs} - {d.filename for d in new.docs})}


def resurvey(run_dir: Path, new_docs: Path, gw: Gateway, today=None, out: Path | None = None) -> dict:
    meta = json.loads((run_dir / "run_meta.json").read_text())
    old_agent = AgentDef.load(run_dir / "agent.yaml")
    cases = [EvalCase.model_validate_json(l) for l in (run_dir / "05_evals" / "cases.jsonl").read_text().splitlines() if l]
    old_corpus = Corpus.from_folder(meta["docs"])
    new_corpus = Corpus.from_folder(new_docs)
    diff = diff_corpora(old_corpus, new_corpus)
    old_results = {r["case"]: r for r in json.loads(next(run_dir.glob("06_iterations/v*_final_results.json"), run_dir / "06_iterations/v0_results.json").read_text())}

    # (old agent, new docs)
    r_old_new = run_cases(old_agent, new_corpus, cases, gw, label="old-agent/new-docs", stage="resurvey", today=today)
    # regenerated agent: same compiled rules, re-bound to the new corpus (version map + hash recomputed)
    regen = old_agent.copy_with(corpus_path=str(new_docs), corpus_hash=new_corpus.hash, superseded=new_corpus.superseded,
                                version=old_agent.version + 1)
    r_new_new = run_cases(regen, new_corpus, cases, gw, label="regen-agent/new-docs", stage="resurvey", today=today,
                          cache_tag="regen")
    new_docs_ids = {d.doc_id for d in new_corpus.docs}
    succ = diff["successors"]
    rows = []
    for c in cases:
        before = bool(old_results.get(c.id, {}).get("passed"))
        after = r_new_new.passed(c.id)
        now_docs = {succ.get(d, d) for d in c.expected_docs} & new_docs_ids
        # look for the expected value in the section that held it (or, failing that, the document), not anywhere in the folder
        edited = {ch["old"]: ch["new"] for ch in diff["changed"]}
        same_place = {edited[x] for x in c.expected_chunks if x in edited}
        new_text = " ".join(norm(x.text) for x in new_corpus.chunks
                            if (x.chunk_id in same_place if same_place else (not now_docs or x.doc_id in now_docs)))
        if before and not after:
            if c.expected_docs and not now_docs:
                cls = "ORPHANED"
            elif c.key_facts and not all(any(norm(v) in new_text for v in kf.variants) for kf in c.key_facts):
                cls = "STALE_GOLD"
            else:
                cls = "REGRESSION"
        elif not before and after:
            cls = "FIXED_BY_UPDATE"
        else:
            cls = "unchanged_pass" if before else "unchanged_fail"
        rows.append({"case": c.id, "category": c.category, "question": c.question, "class": cls,
                     "old_agent_old_docs": before, "old_agent_new_docs": r_old_new.passed(c.id), "regen_agent_new_docs": after,
                     "answer_now": r_new_new.answers[c.id].answer[:200]})
    counts = {}
    for r in rows:
        counts[r["class"]] = counts.get(r["class"], 0) + 1
    report = {"run": str(run_dir), "new_docs": str(new_docs), "new_corpus_hash": folder_hash(new_docs), "diff": diff,
              "counts": counts, "cases": rows,
              "scores": {"old_agent_old_docs": sum(r["old_agent_old_docs"] for r in rows),
                         "old_agent_new_docs": sum(r["old_agent_new_docs"] for r in rows),
                         "regen_agent_new_docs": sum(r["regen_agent_new_docs"] for r in rows), "n": len(rows)}}
    out = out or run_dir / "resurvey"
    out.mkdir(parents=True, exist_ok=True)
    (out / "resurvey.json").write_text(json.dumps(report, indent=2))
    (out / "resurvey.md").write_text(resurvey_md(report))
    regen.save(out / "agent.yaml")
    return report


def resurvey_md(r: dict) -> str:
    d, s = r["diff"], r["scores"]
    L = ["# Resurvey (regression mode)", "",
         f"The documents changed, so the previous certificate is **SURVEY-DUE**. The old eval set was re-run.", "",
         f"**Document changes:** {len(d['changed'])} sections changed, {len(d['added'])} added, {len(d['removed'])} removed"
         + (f"; new files {d['docs_added']}" if d["docs_added"] else "") + (f"; removed files {d['docs_removed']}" if d["docs_removed"] else ""), ""]
    for ch in d["changed"][:12]:
        L.append(f"- {ch['section']}: numbers removed {ch['numbers_removed']} → added {ch['numbers_added']}")
    L += ["", "| Scoring | Passed |", "|---|---|",
          f"| old agent, old documents | {s['old_agent_old_docs']}/{s['n']} |",
          f"| old agent, new documents | {s['old_agent_new_docs']}/{s['n']} |",
          f"| regenerated agent, new documents | {s['regen_agent_new_docs']}/{s['n']} |", "",
          "**What broke and why:** " + ", ".join(f"{k}: {v}" for k, v in sorted(r["counts"].items())), "",
          "| Case | Class | Question | Answer now |", "|---|---|---|---|"]
    for row in r["cases"]:
        if row["class"] in ("REGRESSION", "STALE_GOLD", "ORPHANED", "FIXED_BY_UPDATE"):
            L.append(f"| {row['case']} | {row['class']} | {row['question'][:80]} | {row['answer_now'][:90]} |")
    L += ["", "_STALE_GOLD cases are outdated tests (the documents changed the answer), not agent failures: regenerate them. "
          "REGRESSION cases are real breaks._"]
    return "\n".join(L)
