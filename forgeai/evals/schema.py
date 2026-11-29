from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

Behaviour = Literal["answer", "refuse", "clarify_or_cover", "correct_premise", "partial", "any"]


class KeyFact(BaseModel):
    label: str
    variants: list[str]  # any one variant appearing (normalised) counts


class EvalCase(BaseModel):
    id: str
    category: str
    view: Literal["doc", "user", "trial"] = "doc"
    split: Literal["dev", "sealed"] = "dev"
    question: str
    expected: Behaviour = "answer"
    refusal_types: list[str] = Field(default_factory=list)  # acceptable refusal types when expected refuse
    key_facts: list[KeyFact] = Field(default_factory=list)
    conditions: list[str] = Field(default_factory=list)  # deciding conditions that must be mentioned (keywords)
    expected_chunks: list[str] = Field(default_factory=list)
    expected_docs: list[str] = Field(default_factory=list)
    gold_answer: str = ""
    must_not_contain: list[str] = Field(default_factory=list)
    alternatives: list[str] = Field(default_factory=list)  # ambiguous questions: the values the question could mean
    required_tools: list[str] = Field(default_factory=list)
    forbidden_tools: list[str] = Field(default_factory=list)
    overlap: str = ""  # high | med | low (lexical overlap with the source chunk)
    closed_book: bool | None = None
    topic: str = ""  # grouping key for the dev/sealed split
    requirement: str = ""
    provenance: str = ""
    notes: str = ""


class FunnelRow(BaseModel):
    category: str
    generated: int = 0
    kept: int = 0
    dropped: dict[str, int] = Field(default_factory=dict)
