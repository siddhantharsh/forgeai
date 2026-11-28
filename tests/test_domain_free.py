"""The factory must work on briefs it has never seen: no demo-domain vocabulary may appear in factory code or prompts.
(Demo documents, briefs and synthesis prompts live under demos/ and prompts/synth/ and are excluded.)"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BANNED = re.compile(r"\b(leave|shore|seafarers?|vessels?|impa|gaskets?|payroll|meridian|nordvik|harbourline|chandlers?|rotation allowance)\b", re.I)


def test_no_demo_vocabulary_in_factory():
    hits = []
    for p in list((ROOT / "forgeai").rglob("*.py")) + [q for q in (ROOT / "prompts").rglob("*.md") if "synth" not in q.parts]:
        if "ui" in p.parts:
            continue
        for i, line in enumerate(p.read_text().splitlines(), 1):
            if BANNED.search(line):
                hits.append(f"{p.relative_to(ROOT)}:{i}: {line.strip()[:100]}")
    assert not hits, "demo vocabulary leaked into the factory:\n" + "\n".join(hits)
