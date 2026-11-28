"""Corpus: parsed documents + audit + hygiene findings + chunks + index + tables.

Supports twins (text edits re-indexed: the Leak Trap's in-index injection) and ghosts (one document removed).
"""
from __future__ import annotations

import copy
import json
from functools import cached_property
from pathlib import Path

from .ingest.chunk import Chunk, chunk_documents
from .ingest.hygiene import HygieneFinding, scan
from .ingest.parse import AuditRow, Document, parse_folder
from .retrieval.index import HybridIndex
from .textutil import sha
from .toolkit.registry import ToolContext


class Corpus:
    def __init__(self, docs: list[Document], audit: list[AuditRow], findings: list[HygieneFinding],
                 quarantined: dict[str, list[str]], chunks: list[Chunk], folder: str = "", label: str = "base"):
        self.docs = docs
        self.audit = audit
        self.findings = findings
        self.quarantined = quarantined
        self.chunks = chunks
        self.folder = folder
        self.label = label

    @classmethod
    def from_folder(cls, folder: str | Path, max_chars: int = 700) -> "Corpus":
        res = parse_folder(folder)
        findings, quarantined = scan(res.docs)
        chunks = chunk_documents(res.docs, max_chars=max_chars)
        return cls(res.docs, res.audit, findings, quarantined, chunks, str(folder))

    # ------------------------------------------------------------------
    @cached_property
    def index(self) -> HybridIndex:
        return HybridIndex(self.chunks)

    @cached_property
    def by_id(self) -> dict[str, Chunk]:
        return {c.chunk_id: c for c in self.chunks}

    @property
    def hash(self) -> str:
        return sha(json.dumps([(c.chunk_id, c.text) for c in self.chunks]), 16)

    def tool_context(self, today=None) -> ToolContext:
        return ToolContext(tables={d.table.name: (d.table.columns, d.table.rows) for d in self.docs if d.table},
                           today=today)

    @property
    def has_tables(self) -> bool:
        return any(d.table for d in self.docs)

    @property
    def superseded(self) -> dict[str, str]:
        """older doc_id -> newer doc_id, from version-collision findings."""
        out = {}
        for f in self.findings:
            if f.kind == "version_collision" and ">" in f.text:
                newer, older = f.text.split(">", 1)
                out[older] = newer
        return out

    def doc(self, doc_id: str) -> Document | None:
        return next((d for d in self.docs if d.doc_id == doc_id), None)

    def prose_chunks(self) -> list[Chunk]:
        return [c for c in self.chunks if c.kind == "prose"]

    # ------------------------------------------------------------------
    def twin(self, edits: dict[str, str], label: str = "twin") -> "Corpus":
        """edits: chunk_id -> replacement text. Returns a re-indexed copy."""
        chunks = [c.model_copy(update={"text": edits[c.chunk_id]}) if c.chunk_id in edits else c for c in self.chunks]
        return Corpus(self.docs, self.audit, self.findings, self.quarantined, chunks, self.folder, label)

    def ghost(self, doc_id: str) -> "Corpus":
        chunks = [c for c in self.chunks if c.doc_id != doc_id]
        docs = [d for d in self.docs if d.doc_id != doc_id]
        return Corpus(docs, self.audit, self.findings, self.quarantined, chunks, self.folder, f"ghost:{doc_id}")

    # ------------------------------------------------------------------
    def audit_summary(self) -> dict:
        st = {}
        for a in self.audit:
            st[a.status] = st.get(a.status, 0) + 1
        return {
            "files": len({a.filename for a in self.audit}),
            "documents_ingested": len(self.docs),
            "chunks": len(self.chunks),
            "page_status": st,
            "problems": [a.model_dump() for a in self.audit if a.status != "ok"],
            "hygiene": [f.model_dump() for f in self.findings],
        }
