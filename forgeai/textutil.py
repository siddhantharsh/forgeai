"""Small shared text utilities: number extraction/normalisation, hashing."""
from __future__ import annotations

import hashlib
import re

_NUM = re.compile(r"(?<![\w.])[-+]?\d{1,3}(?:,\d{3})+(?:\.\d+)?|(?<![\w.])[-+]?\d+(?:\.\d+)?")


def numbers(text: str) -> set[str]:
    """Normalised numeric tokens: '2,500' -> '2500', '44.00' -> '44', '3%' -> '3'. Identifiers like 330101 kept."""
    out = set()
    for m in _NUM.findall(text or ""):
        v = m.replace(",", "").lstrip("+")
        try:
            f = float(v)
            out.add(str(int(f)) if f == int(f) else str(round(f, 4)).rstrip("0").rstrip("."))
        except ValueError:
            continue
    return out


def material_numbers(text: str) -> set[str]:
    """Numbers that carry meaning in an answer (drop list markers like 1, 2 when they're section refs)."""
    nums = numbers(text)
    # section references like 3.5 / 4.2 are kept; single digits stay (they often are the answer: '3 days')
    return nums


def sha(text: str, n: int = 12) -> str:
    return hashlib.sha256(text.encode()).hexdigest()[:n]


def norm(s: str) -> str:
    return re.sub(r"\s+", " ", (s or "").lower()).strip()
