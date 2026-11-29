"""Declarative agent definition: everything `forge chat` needs to run an agent, nothing it doesn't."""
from __future__ import annotations

from pathlib import Path
from typing import Literal

import yaml
from pydantic import BaseModel, Field

REFUSAL_TYPES = ["not_covered", "ambiguous", "false_premise", "conflict", "out_of_domain", "needs_human"]

SECTION_ORDER = ["role", "scope", "evidence", "refusal", "tools", "format", "tone"]


class Bullet(BaseModel):
    id: str
    text: str
    source: str = ""  # requirement id, doc span, or "default"


class PromptSpec(BaseModel):
    sections: dict[str, list[Bullet]] = Field(default_factory=dict)

    def render(self) -> str:
        parts = []
        for name in SECTION_ORDER + [s for s in self.sections if s not in SECTION_ORDER]:
            bullets = self.sections.get(name)
            if not bullets:
                continue
            parts.append(f"## {name.upper()}")
            parts.extend(f"- [{b.id}] {b.text}" for b in bullets)
        return "\n".join(parts)

    def all_bullets(self) -> list[Bullet]:
        return [b for name in self.sections for b in self.sections[name]]

    def length(self) -> int:
        return len(self.render())

    def next_id(self, section: str) -> str:
        prefix = section[:3].upper()
        n = 1 + max([int(b.id.split("-")[-1]) for b in self.sections.get(section, []) if b.id.split("-")[-1].isdigit()] or [0])
        return f"{prefix}-{n}"


class RetrievalSpec(BaseModel):
    top_k: int = 5
    pool: int = 30
    rerank: bool = False
    chunk_max_chars: int = 700
    recency_precedence: bool = True
    applicability_mode: Literal["off", "soft", "filter"] = "off"
    applicability: dict[str, str] = Field(default_factory=dict)  # axis -> value (e.g. who: <served group>)
    min_top_sim: float = 0.0  # below this dense similarity with no lexical hit -> not_covered
    gate_ignores_lexical: bool = False  # if True the gate applies even when BM25 found a keyword match


class ToolBinding(BaseModel):
    name: str
    reason: str = ""
    requirement: str = ""
    evidence: str = ""


class ContractSpec(BaseModel):
    refusal_types: list[str] = Field(default_factory=lambda: list(REFUSAL_TYPES))
    handoff: str = "Please contact the responsible team for help with this."
    disclosure: str = "I'm an automated assistant; I answer only from the provided documents."
    require_citations: bool = True
    refuse_own_record: bool = False  # set when the brief asks for personal records the documents cannot hold


class AgentDef(BaseModel):
    name: str
    version: int = 0
    brief: str = ""
    audience: str = ""
    scope_summary: str = ""
    prompt: PromptSpec = Field(default_factory=PromptSpec)
    retrieval: RetrievalSpec = Field(default_factory=RetrievalSpec)
    tools: list[ToolBinding] = Field(default_factory=list)
    contract: ContractSpec = Field(default_factory=ContractSpec)
    superseded: dict[str, str] = Field(default_factory=dict)  # older doc_id -> newer doc_id
    corpus_path: str = ""
    corpus_hash: str = ""
    model_role: str = "agent"
    runtime_guards: bool = True  # citation / number / commitment enforcement (off only for the Sister Ship comparison)

    @property
    def tool_names(self) -> set[str]:
        return {t.name for t in self.tools}

    def save(self, path: str | Path):
        Path(path).write_text(yaml.safe_dump(self.model_dump(), sort_keys=False, allow_unicode=True, width=110))

    @classmethod
    def load(cls, path: str | Path) -> "AgentDef":
        return cls.model_validate(yaml.safe_load(Path(path).read_text()))

    def copy_with(self, **kw) -> "AgentDef":
        return self.model_copy(deep=True, update=kw)
