"""Brief Fleet: the factory tests itself on unrelated domains it was never tuned for, and checks factory-level
invariants. The result is a factory-level certificate (fleet/report.md)."""
from __future__ import annotations

import json
import time
from pathlib import Path

from .build import build
from .certificate import verify
from .gateway.llm import Gateway

ROOT = Path(__file__).resolve().parents[1]


def run_fleet(names: list[str] | None, gw: Gateway, out_root: Path, today=None) -> dict:
    rows = []
    for d in sorted((ROOT / "fleet").iterdir()):
        if not d.is_dir() or (names and d.name not in names):
            continue
        exp = json.loads((d / "expected.json").read_text())
        out = out_root / d.name
        t0, tok0 = time.time(), gw.total_tokens()
        err = ""
        try:
            build(d / "brief.md", d / "docs", out, unattended=True, profile="fleet", gw=gw, today=today)
        except Exception as e:
            err = f"{type(e).__name__}: {e}"[:200]
        row = {"brief": d.name, "seconds": round(time.time() - t0), "tokens": gw.total_tokens() - tok0, "error": err}
        if not err:
            registry = ("csv_lookup", "calculator", "current_date", "http_api")
            agent_yaml = (out / "agent.yaml").read_text()
            tools = [t for t in registry if f"name: {t}" in agent_yaml]
            v0_yaml = (out / "04_agent" / "agent_v0.yaml").read_text()
            proposed = [t for t in registry if f"name: {t}" in v0_yaml]
            detached = [t for t in proposed if t not in tools]
            caps = json.loads((out / "02_intake" / "capabilities.json").read_text())
            missing = [c["capability"]["phrase"].lower() for c in caps if c["status"] == "missing"]
            canary = json.loads((out / "07_trials" / "guard_canary.json").read_text())
            n_cases = sum(1 for l in (out / "05_evals" / "cases.jsonl").read_text().splitlines() if l)
            cert = json.loads((out / "certificate.json").read_text())
            checks = {
                # proposal is the factory's claim; ablation may then detach a tool no test needs (e.g. a 5-row table
                # that retrieval shows in full), which is reported, not counted as a failure
                "required tools proposed": all(t in proposed for t in exp["tools"]),
                "forbidden tools absent": not any(t in tools for t in exp["never"]),
                "unsupported capability flagged": all(any(k in m for m in missing) for k in exp["unsupported_keywords"]),
                "guard canary flagged": canary["killed"],
                ">= 20 eval cases": n_cases >= 20,
                "certificate verifies": verify(out)["status"] == "VALID",
            }
            row.update({"tools": tools, "proposed": proposed, "detached_by_ablation": detached, "flagged_missing": missing, "cases": n_cases, "checks": checks,
                        "sealed": cert["headline"].get("Sealed-split score (headline, never optimised on)", ""),
                        "kill_rate": cert["headline"].get("Saboteur kill rate (before → after eval self-repair)", "")})
        rows.append(row)
        (out_root / "fleet.json").write_text(json.dumps(rows, indent=2))
    (out_root / "report.md").write_text(report_md(rows))
    return {"rows": rows}


def report_md(rows: list[dict]) -> str:
    names = ["required tools proposed", "forbidden tools absent", "unsupported capability flagged", "guard canary flagged",
             ">= 20 eval cases", "certificate verifies"]
    L = ["# Brief Fleet: factory self-test on unseen domains", "",
         "The factory ran unattended on six briefs from domains it was never tuned on (documents in Markdown, HTML, TXT, DOCX, "
         "XLSX and CSV). Factory-level invariants:", "",
         "| Brief | " + " | ".join(names) + " | Sealed score | Kill rate | Tools | Time | Tokens |",
         "|---|" + "---|" * (len(names) + 5)]
    passed = total = 0
    for r in rows:
        if r.get("error"):
            L.append(f"| {r['brief']} | ERROR: {r['error']} |" + " |" * (len(names) + 5))
            continue
        cells = []
        for n in names:
            ok = r["checks"].get(n)
            passed += int(bool(ok))
            total += 1
            cells.append("✅" if ok else "❌")
        L.append(f"| {r['brief']} | " + " | ".join(cells) + f" | {r['sealed']} | {r['kill_rate']} | {', '.join(r['tools']) or 'none'}{(' (detached by ablation: ' + ', '.join(r['detached_by_ablation']) + ')') if r.get('detached_by_ablation') else ''} | "
                 f"{r['seconds']}s | {r['tokens']:,} |")
    L += ["", f"**Factory invariants held: {passed}/{total}.**", "",
          "_Each brief asks for one thing its documents cannot support; 'unsupported capability flagged' checks the groundability guard caught it. "
          "A proposed tool is detached when removing it breaks no test case: for a small table, retrieval already shows every row._"]
    return "\n".join(L)
