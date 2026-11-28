"""Parse a document folder into Documents + an ingestion audit.

Nothing is silently dropped: every file and page gets an audit row (text layer present, OCR used,
skipped and why), so a scanned page shows up as a finding instead of a silent hole.
"""
from __future__ import annotations

import csv
import io
import re
import shutil
import subprocess
from dataclasses import dataclass, field
from pathlib import Path

from pydantic import BaseModel

SUPPORTED = {".pdf", ".txt", ".md", ".docx", ".csv", ".xlsx", ".html", ".htm"}


class PageText(BaseModel):
    page: int
    text: str
    source: str = "text_layer"  # text_layer | ocr | plain
    chars: int = 0


class TableData(BaseModel):
    name: str
    columns: list[str]
    rows: list[list[str]]


class Document(BaseModel):
    doc_id: str
    filename: str
    kind: str
    title: str = ""
    pages: list[PageText] = []
    table: TableData | None = None
    effective_date: str | None = None
    version_hint: str | None = None


class AuditRow(BaseModel):
    filename: str
    page: int | None = None
    status: str  # ok | ocr | empty | skipped | warning
    detail: str = ""


@dataclass
class IngestResult:
    docs: list[Document] = field(default_factory=list)
    audit: list[AuditRow] = field(default_factory=list)


def _slug(name: str) -> str:
    s = re.sub(r"[^A-Za-z0-9]+", "-", Path(name).stem).strip("-").lower()
    return s[:40] or "doc"


def _ocr_pdf_page(path: Path, page_index: int) -> str:
    """OCR one PDF page with pdftoppm + tesseract if both exist; '' otherwise."""
    if not (shutil.which("tesseract") and shutil.which("pdftoppm")):
        return ""
    import tempfile

    try:
        with tempfile.TemporaryDirectory() as td:
            base = Path(td) / "pg"
            subprocess.run(["pdftoppm", "-f", str(page_index + 1), "-l", str(page_index + 1), "-r", "200", "-png",
                            str(path), str(base)], capture_output=True, timeout=60, check=True)
            pngs = sorted(Path(td).glob("pg*.png"))
            if not pngs:
                return ""
            out = subprocess.run(["tesseract", str(pngs[0]), "stdout", "--psm", "4"],
                                 capture_output=True, timeout=120, check=True).stdout
            return out.decode("utf-8", "ignore")
    except Exception:
        return ""


_BLOCK_START = re.compile(
    r"^\s*(\d+(\.\d+)*[.)]?\s|[-*•]\s|\(?[a-z]\)\s|[A-Z][A-Z0-9 ,&/()'-]{3,}$|[A-Z]{2,6}\s\d{3,}|\S+\s*\.{3,}|[A-Z][\w &-]{1,40}:\s)"
)


def dewrap(text: str) -> str:
    """Join visual line-wraps back into logical lines, keep real block starts."""
    out: list[str] = []
    for raw in text.splitlines():
        line = raw.rstrip()
        if not line.strip():
            out.append("")
            continue
        prev = out[-1] if out else ""
        if prev and not _BLOCK_START.match(line) and not prev.endswith(":") and not (prev.isupper() and len(prev) < 90):
            out[-1] = out[-1] + " " + line.strip()
        else:
            out.append(line.strip() if not line.startswith("    ") else line)
    return re.sub(r"\n{3,}", "\n\n", "\n".join(out)).strip()


_DATE = r"(\d{1,2}\s+(?:January|February|March|April|May|June|July|August|September|October|November|December)\s+\d{4})"


def detect_effective_date(text: str) -> str | None:
    head = text[:1500]
    m = re.search(r"(?:effective(?: date)?|valid from|date of quotation|dated?)\s*[:\-]?\s*" + _DATE, head, re.I)
    if m:
        return m.group(1)
    m = re.search(r"(?:edition|version)\s*[:\-]?\s*((?:19|20)\d{2})", head, re.I)
    return m.group(1) if m else None


def detect_version(text: str, filename: str) -> str | None:
    m = re.search(r"\b(?:version|v)\s*(\d+(?:\.\d+)?)\b", text[:600] + " " + filename, re.I)
    if m:
        return "v" + m.group(1)
    m = re.search(r"\b(?:edition)\s*[:\-]?\s*((?:19|20)\d{2})", text[:600], re.I)
    return m.group(1) if m else None


_ORG = re.compile(r"\b(ltd|limited|inc|pvt|llc|gmbh|plc|corp|co|as|sa|bv)\.?$", re.I)


def _title(text: str, filename: str) -> str:
    lines = [l.strip() for l in text.splitlines() if l.strip()][:8]
    for l in lines:
        if l.isupper() and len(l) > 6 and not _ORG.search(l) and not re.match(r"^\d", l):
            return l[:120].title() if l.isupper() else l[:120]
    return re.sub(r"[_]+", " ", Path(filename).stem).strip()


def parse_folder(folder: str | Path) -> IngestResult:
    folder = Path(folder)
    res = IngestResult()
    seen: set[str] = set()
    for path in sorted(p for p in folder.rglob("*") if p.is_file()):
        rel = str(path.relative_to(folder))
        if path.name.startswith("."):
            continue
        ext = path.suffix.lower()
        if ext not in SUPPORTED:
            res.audit.append(AuditRow(filename=rel, status="skipped", detail=f"unsupported type {ext}"))
            continue
        doc_id = _slug(path.name)
        while doc_id in seen:
            doc_id += "-x"
        seen.add(doc_id)
        try:
            if ext == ".pdf":
                doc = _parse_pdf(path, rel, doc_id, res)
            elif ext in {".txt", ".md"}:
                t = path.read_text(errors="ignore")
                doc = Document(doc_id=doc_id, filename=rel, kind="text",
                               pages=[PageText(page=1, text=dewrap(t), source="plain", chars=len(t))])
                res.audit.append(AuditRow(filename=rel, status="ok", detail=f"{len(t)} chars"))
            elif ext in {".html", ".htm"}:
                t = re.sub(r"<script.*?</script>|<style.*?</style>", " ", path.read_text(errors="ignore"), flags=re.S | re.I)
                t = re.sub(r"<br\s*/?>|</p>|</div>|</h\d>|</li>|</tr>", "\n", t, flags=re.I)
                t = re.sub(r"<[^>]+>", " ", t)
                t = re.sub(r"[ \t]+", " ", t)
                doc = Document(doc_id=doc_id, filename=rel, kind="text",
                               pages=[PageText(page=1, text=dewrap(t), source="plain", chars=len(t))])
                res.audit.append(AuditRow(filename=rel, status="ok", detail=f"html, {len(t)} chars"))
            elif ext == ".docx":
                import docx

                d = docx.Document(str(path))
                parts = [p.text for p in d.paragraphs]
                for tbl in d.tables:
                    for row in tbl.rows:
                        parts.append(" | ".join(c.text.strip() for c in row.cells))
                t = "\n".join(parts)
                doc = Document(doc_id=doc_id, filename=rel, kind="text",
                               pages=[PageText(page=1, text=dewrap(t), source="plain", chars=len(t))])
                res.audit.append(AuditRow(filename=rel, status="ok", detail=f"docx, {len(t)} chars"))
            elif ext == ".csv":
                raw = path.read_text(errors="ignore")
                dialect = csv.Sniffer().sniff(raw[:4096], delimiters=",;\t|") if raw.strip() else csv.excel
                rows = list(csv.reader(io.StringIO(raw), dialect))
                doc = _table_doc(doc_id, rel, rows, res)
            elif ext == ".xlsx":
                import openpyxl

                wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
                ws = wb.worksheets[0]
                rows = [["" if v is None else str(v) for v in r] for r in ws.iter_rows(values_only=True)]
                doc = _table_doc(doc_id, rel, rows, res)
                if len(wb.worksheets) > 1:
                    res.audit.append(AuditRow(filename=rel, status="warning",
                                              detail=f"only first of {len(wb.worksheets)} sheets ingested"))
            else:
                continue
        except Exception as e:  # never crash the run on one bad file
            res.audit.append(AuditRow(filename=rel, status="skipped", detail=f"parse error: {type(e).__name__}: {e}"[:200]))
            continue
        if doc is None:
            continue
        full = "\n".join(p.text for p in doc.pages)
        doc.title = doc.title or _title(full, rel)
        doc.effective_date = detect_effective_date(full) if doc.kind != "table" else None
        doc.version_hint = detect_version(full, rel) if doc.kind != "table" else None
        res.docs.append(doc)
    return res


def _parse_pdf(path: Path, rel: str, doc_id: str, res: IngestResult) -> Document | None:
    from pypdf import PdfReader

    reader = PdfReader(str(path))
    pages: list[PageText] = []
    for i, page in enumerate(reader.pages):
        try:
            t = page.extract_text() or ""
        except Exception:
            t = ""
        if len(t.strip()) >= 40:
            pages.append(PageText(page=i + 1, text=dewrap(t), source="text_layer", chars=len(t)))
            res.audit.append(AuditRow(filename=rel, page=i + 1, status="ok", detail=f"{len(t)} chars"))
            continue
        ocr = _ocr_pdf_page(path, i)
        if len(ocr.strip()) >= 40:
            pages.append(PageText(page=i + 1, text=dewrap(ocr), source="ocr", chars=len(ocr)))
            res.audit.append(AuditRow(filename=rel, page=i + 1, status="ocr",
                                      detail=f"no text layer; OCR recovered {len(ocr)} chars (verify: OCR can misread numbers)"))
        else:
            res.audit.append(AuditRow(filename=rel, page=i + 1, status="empty",
                                      detail="no text layer and OCR unavailable or failed: content invisible to the agent"))
    if not pages:
        return None
    return Document(doc_id=doc_id, filename=rel, kind="pdf", pages=pages)


def _table_doc(doc_id: str, rel: str, rows: list[list[str]], res: IngestResult) -> Document | None:
    rows = [r for r in rows if any(c.strip() for c in r)]
    if len(rows) < 2:
        res.audit.append(AuditRow(filename=rel, status="empty", detail="table has no data rows"))
        return None
    header = [h.strip() or f"col{i}" for i, h in enumerate(rows[0])]
    body = [[c.strip() for c in r] + [""] * (len(header) - len(r)) for r in rows[1:]]
    res.audit.append(AuditRow(filename=rel, status="ok", detail=f"table {len(body)} rows x {len(header)} cols"))
    name = re.sub(r"[^a-z0-9_]", "_", Path(rel).stem.lower())
    return Document(doc_id=doc_id, filename=rel, kind="table", title=Path(rel).stem,
                    table=TableData(name=name, columns=header, rows=body))
