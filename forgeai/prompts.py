"""Load committed prompt templates from prompts/<name>.md. Placeholders use $name (string.Template),
so JSON braces inside prompts need no escaping."""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from string import Template

PROMPT_DIR = Path(__file__).resolve().parents[1] / "prompts"


@lru_cache(maxsize=None)
def _raw(name: str) -> str:
    return (PROMPT_DIR / f"{name}.md").read_text()


def P(name: str, **kw) -> tuple[str, str]:
    """Return (system, user) from a template with '### SYSTEM' and '### USER' sections."""
    raw = _raw(name)
    if "### USER" in raw:
        sys_part, user_part = raw.split("### USER", 1)
        sys_part = sys_part.replace("### SYSTEM", "").strip()
    else:
        sys_part, user_part = "", raw
    return Template(sys_part).safe_substitute(**kw).strip(), Template(user_part).safe_substitute(**kw).strip()
