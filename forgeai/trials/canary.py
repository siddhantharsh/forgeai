"""S9 guard canary: a fake capability is injected into the brief; the groundability guard must flag it as unsupported.
If the guard calls the canary 'covered', the guard itself is broken and its other verdicts are suspect."""
from __future__ import annotations

from ..corpus import Corpus
from ..gateway.llm import Gateway
from ..intake import probe

CANARIES = [
    ("explain the pet-insurance benefit", ["Does my plan cover vet bills for my dog?", "How do I claim reimbursement for my cat's surgery?"]),
    ("book a seat on the company shuttle bus", ["Can you reserve me a shuttle seat for tomorrow morning?", "What time does the shuttle depart on Fridays?"]),
]


def run_canary(corpus: Corpus, gw: Gateway) -> dict:
    rows = []
    for phrase, qs in CANARIES:
        verdicts = [probe(q, corpus, gw).verdict for q in qs]
        rows.append({"capability": phrase, "verdicts": verdicts, "flagged": all(v == "missing" for v in verdicts)})
    return {"canaries": rows, "killed": all(r["flagged"] for r in rows)}
