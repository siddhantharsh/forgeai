"""Render synthesized demo sources (demos/<demo>/source/*) into the document folders ForgeAI ingests
(demos/<demo>/docs/). Text files become PDFs; files whose name contains '_scan' become image-only PDFs
(no text layer), like a scanned page. CSV files are copied unchanged."""
from __future__ import annotations

import shutil
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, Preformatted, SimpleDocTemplate, Spacer

ROOT = Path(__file__).resolve().parents[1]


def text_pdf(src: Path, dst: Path):
    lines = src.read_text().splitlines()
    title_style = ParagraphStyle("t", fontName="Helvetica-Bold", fontSize=12, leading=15, spaceAfter=2)
    head_style = ParagraphStyle("h", fontName="Helvetica-Bold", fontSize=10, leading=13, spaceBefore=6)
    body_style = ParagraphStyle("b", fontName="Helvetica", fontSize=9.5, leading=12.5)
    mono_style = ParagraphStyle("m", fontName="Courier", fontSize=8.2, leading=10.5)
    flow = []
    for i, line in enumerate(lines):
        esc = line.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
        if not line.strip():
            flow.append(Spacer(1, 4))
        elif i < 3:
            flow.append(Paragraph(esc, title_style))
        elif line.startswith("    ") or "...." in line:
            flow.append(Preformatted(line, mono_style))
        elif line.isupper() or (line[:2].strip().rstrip(".").isdigit() and line.split(" ", 1)[-1].isupper()):
            flow.append(Paragraph(esc, head_style))
        else:
            flow.append(Paragraph(esc, body_style))
    doc = SimpleDocTemplate(str(dst), pagesize=A4, leftMargin=18 * mm, rightMargin=18 * mm,
                            topMargin=16 * mm, bottomMargin=16 * mm, title=src.stem, author="synthetic demo")
    doc.build(flow)


def scan_pdf(src: Path, dst: Path):
    W, H = 1240, 1754  # A4 at 150 dpi
    img = Image.new("L", (W, H), 246)
    d = ImageDraw.Draw(img)
    try:
        font = ImageFont.truetype("DejaVuSans.ttf", 22)
        bold = ImageFont.truetype("DejaVuSans-Bold.ttf", 24)
    except OSError:
        font = bold = ImageFont.load_default()
    y = 90
    for i, line in enumerate(src.read_text().splitlines()):
        f = bold if i < 3 or line.isupper() else font
        # naive wrap
        words, cur = line.split(" "), ""
        for w in words:
            if d.textlength(cur + " " + w, font=f) > W - 180:
                d.text((90, y), cur, fill=35, font=f)
                y += 32
                cur = w
            else:
                cur = (cur + " " + w).strip()
        d.text((90, y), cur, fill=35, font=f)
        y += 32 if line.strip() else 18
    img = img.rotate(0.6, fillcolor=246).filter(ImageFilter.GaussianBlur(0.6))
    img.convert("RGB").save(dst, "PDF", resolution=150.0)


def render(demo: str):
    src_dir = ROOT / "demos" / demo / "source"
    out = ROOT / "demos" / demo / "docs"
    out.mkdir(parents=True, exist_ok=True)
    for f in sorted(src_dir.iterdir()):
        if f.suffix == ".csv":
            shutil.copy(f, out / f.name)
        elif f.suffix == ".txt":
            dst = out / (f.stem + ".pdf")
            (scan_pdf if "_scan" in f.stem else text_pdf)(f, dst)
        print("rendered", f.name)


if __name__ == "__main__":
    for demo in sys.argv[1:] or ["hr_shore", "ship_spares"]:
        render(demo)
