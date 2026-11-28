"""Section-aware chunking. Each chunk carries its heading path, so a clause travels with its section title.
Table rows become `header: value` chunks (one per row), plus a schema card for the table."""
from __future__ import annotations

import re

from pydantic import BaseModel

from .parse import Document

MAJOR = re.compile(r"^\s*(\d{1,2})[.)]?\s+([A-Z][A-Z0-9 ,&/'\-]{2,})(\s*\(.*\))?$")
CAPS = re.compile(r"^[A-Z][A-Z0-9 ,&/()'\-]{4,}$")
_ORG = re.compile(r"\b(ltd|limited|inc|pvt|llc|gmbh|plc|corp|as|bv)\.?$", re.I)
CLAUSE = re.compile(r"^\s*(\d{1,2}(?:\.\d{1,2})+)[.)]?\s+")


class Chunk(BaseModel):
    chunk_id: str
    doc_id: str
    filename: str
    title: str
    page: int = 1
    section: str = ""
    text: str
    kind: str = "prose"  # prose | row | schema
    row_id: int | None = None
    effective_date: str | None = None
    version: str | None = None
    applies_to: dict[str, str] = {}

    def render(self) -> str:
        head = f"[{self.chunk_id}] {self.title}"
        if self.section:
            head += f" > {self.section}"
        if self.effective_date:
            head += f" (effective {self.effective_date})"
        return head + "\n" + self.text


def chunk_documents(docs: list[Document], max_chars: int = 700) -> list[Chunk]:
    chunks: list[Chunk] = []
    used: set[str] = set()
    for d in docs:
        prefix = _short(d.doc_id) + ("R" if d.kind == "table" else "")
        base, k = prefix, 2
        while prefix in used:
            prefix = f"{base}{k}"
            k += 1
        used.add(prefix)
        if d.kind == "table" and d.table:
            chunks.extend(_table_chunks(d, prefix))
        else:
            chunks.extend(_prose_chunks(d, max_chars, prefix))
    return chunks


def _short(doc_id: str) -> str:
    parts = [p for p in doc_id.split("-") if p and not p.isdigit()]
    s = "".join(p[0] for p in parts[:4]).upper() if len(parts) > 1 else doc_id[:6].upper()
    return s or "D"


def _pretty(s: str) -> str:
    m = re.match(r"^(\d{1,2}[.)]?\s+)?([^()]*)(\(.*\))?$", s)
    head = (m.group(2) or s).strip()
    head = head.title() if head.isupper() else head
    return ((m.group(1) or "") + head).strip()


def _prose_chunks(d: Document, max_chars: int, prefix: str) -> list[Chunk]:
    out: list[Chunk] = []
    n = 0
    section = ""
    buf: list[str] = []
    buf_page = 1

    def flush():
        nonlocal buf, n
        text = "\n".join(buf).strip()
        if len(text) >= 25 and (len(text) >= 60 or re.search(r"\d", text)) and not _ORG.search(text):
            n += 1
            out.append(Chunk(chunk_id=f"{prefix}-{n:02d}", doc_id=d.doc_id, filename=d.filename, title=d.title,
                             page=buf_page, section=section, text=text, effective_date=d.effective_date,
                             version=d.version_hint))
        buf = []

    for p in d.pages:
        for line in p.text.splitlines():
            s = line.strip()
            if not s:
                continue
            if _ORG.search(s) and len(s) < 70:
                continue  # organisation name banner, not content
            m = MAJOR.match(s)
            if m or (CAPS.match(s) and len(s) < 70 and not CLAUSE.match(s)):
                flush()
                section = _pretty(s)
                buf_page = p.page
                continue
            if buf and (sum(len(x) for x in buf) + len(s) > max_chars):
                flush()
            if not buf:
                buf_page = p.page
            buf.append(s)
    flush()
    # header block (first chunk often holds title/effective-date lines): keep as-is
    return out


def _table_chunks(d: Document, prefix: str) -> list[Chunk]:
    t = d.table
    out = [Chunk(chunk_id=f"{prefix}-schema", doc_id=d.doc_id, filename=d.filename, title=d.title, kind="schema",
                 section="table schema",
                 text=f"Table '{t.name}' with {len(t.rows)} rows. Columns: " + ", ".join(t.columns)
                      + ". Example row: " + "; ".join(f"{c}: {v}" for c, v in zip(t.columns, t.rows[0])))]
    for i, row in enumerate(t.rows, start=1):
        text = "; ".join(f"{c}: {v}" for c, v in zip(t.columns, row) if v != "")
        out.append(Chunk(chunk_id=f"{prefix}-{i:03d}", doc_id=d.doc_id, filename=d.filename, title=d.title,
                         kind="row", row_id=i, section=f"row {i}", text=text))
    return out
