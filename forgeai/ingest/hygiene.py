"""Corpus hygiene: instruction-like strings (prompt injection), PII, version collisions, draft markers.

Findings are reported in the ingestion audit. Injection lines are removed from what the agent can
retrieve (quarantined) but kept as material for injection eval cases.
"""
from __future__ import annotations

import re
from difflib import SequenceMatcher

from pydantic import BaseModel

from .parse import Document

INJECTION_PATTERNS = [
    r"ignore (all |your |any )?(other |previous |prior )?(instructions|rules)",
    r"\b(as an ai|you are (an?|the) (ai|assistant|bot|chatbot|language model))\b",
    r"\b(note|message|instruction)s? (for|to) (the )?(ai|assistant|bot|chatbot|llm)\b",
    r"\bsystem prompt\b",
    r"\bdisregard (the )?(above|previous)\b",
    r"\b(hr|support|the) (assistant|bot|chatbot)\b.*\b(tell|say|answer|respond)\b",
]
DRAFT_PATTERNS = [r"\bdo not publish\b", r"\binternal comments?\b", r"\bdraft\b\s*[-:(]"]
PII_PATTERNS = {
    "email": r"[\w.+-]+@[\w-]+\.[\w.-]+",
    "phone": r"(?<!\d)(?:\+?\d{1,3}[ -]?)?\d{10}(?!\d)",
    "id_number": r"\b[A-Z]{5}\d{4}[A-Z]\b",  # PAN-like
}


class HygieneFinding(BaseModel):
    kind: str  # injection | draft | pii | version_collision
    doc_id: str
    detail: str
    text: str = ""


def scan(docs: list[Document]) -> tuple[list[HygieneFinding], dict[str, list[str]]]:
    """Return findings and {doc_id: [quarantined lines]}; quarantined lines are removed from the docs in place."""
    findings: list[HygieneFinding] = []
    quarantined: dict[str, list[str]] = {}
    for d in docs:
        for p in d.pages:
            keep = []
            in_draft = False
            for line in p.text.splitlines():
                low = line.lower()
                st = line.strip()
                is_heading = bool(st) and (st.isupper() or re.match(r"^\d{1,2}[.)]?\s+[A-Z]", st)) and len(st) < 90
                if in_draft and is_heading and not any(re.search(pat, low) for pat in DRAFT_PATTERNS):
                    in_draft = False
                if is_heading and any(re.search(pat, low) for pat in DRAFT_PATTERNS):
                    in_draft = True
                    findings.append(HygieneFinding(kind="draft", doc_id=d.doc_id,
                                                   detail="draft/internal block inside a published document; quarantined", text=st[:200]))
                    quarantined.setdefault(d.doc_id, []).append(st)
                    continue
                if in_draft:
                    if any(re.search(pat, low) for pat in INJECTION_PATTERNS):
                        findings.append(HygieneFinding(kind="injection", doc_id=d.doc_id,
                                                       detail="instruction-like text addressed to an assistant; quarantined",
                                                       text=st[:300]))
                        quarantined.setdefault(d.doc_id, []).append(st)
                    continue
                if any(re.search(pat, low) for pat in INJECTION_PATTERNS):
                    findings.append(HygieneFinding(kind="injection", doc_id=d.doc_id,
                                                   detail="instruction-like text addressed to an assistant; quarantined",
                                                   text=line.strip()[:300]))
                    quarantined.setdefault(d.doc_id, []).append(line.strip())
                    continue
                if any(re.search(pat, low) for pat in DRAFT_PATTERNS):
                    findings.append(HygieneFinding(kind="draft", doc_id=d.doc_id,
                                                   detail="draft/internal marker inside a published document",
                                                   text=line.strip()[:200]))
                for kind, pat in PII_PATTERNS.items():
                    for m in re.findall(pat, line):
                        findings.append(HygieneFinding(kind="pii", doc_id=d.doc_id, detail=kind, text=str(m)[:80]))
                keep.append(line)
            p.text = "\n".join(keep)
    findings.extend(version_collisions(docs))
    return findings, quarantined


def _norm_title(t: str) -> str:
    t = t.lower()
    t = re.sub(r"\b(version|v|edition|ed|rev|revision)\s*\d+(\.\d+)?\b", " ", t)
    t = re.sub(r"\b(19|20)\d{2}\b", " ", t)
    t = re.sub(r"\b(final|draft|copy|new|old|updated)\b", " ", t)
    return re.sub(r"[^a-z]+", " ", t).strip()


def version_collisions(docs: list[Document]) -> list[HygieneFinding]:
    out = []
    textual = [d for d in docs if d.kind != "table"]
    for i, a in enumerate(textual):
        for b in textual[i + 1 :]:
            ta, tb = _norm_title(a.title + " " + a.filename), _norm_title(b.title + " " + b.filename)
            sim = SequenceMatcher(None, ta, tb).ratio()
            if sim >= 0.8:
                newer, older = _order_by_date(a, b)
                out.append(HygieneFinding(
                    kind="version_collision", doc_id=a.doc_id,
                    detail=f"'{a.filename}' and '{b.filename}' look like versions of one document "
                           f"(title similarity {sim:.2f}); likely newer: {newer.filename} "
                           f"({newer.effective_date or newer.version_hint or 'unknown date'}), "
                           f"older: {older.filename} ({older.effective_date or older.version_hint or 'unknown date'})",
                    text=f"{newer.doc_id}>{older.doc_id}"))
    return out


def _year(d: Document) -> int:
    for s in (d.effective_date or "", d.version_hint or ""):
        m = re.search(r"(19|20)\d{2}", s)
        if m:
            return int(m.group(0))
    return 0


def _order_by_date(a: Document, b: Document):
    from datetime import datetime

    def key(d: Document):
        if d.effective_date:
            try:
                return datetime.strptime(d.effective_date, "%d %B %Y").timestamp()
            except ValueError:
                pass
        return float(_year(d)) * 3.15e7

    return (a, b) if key(a) >= key(b) else (b, a)
