"""The Class Certificate (R7 honest report).

Every claim points to the trial that earned it, carries an independence level (I0 builder-only ... I3 intervention
with a control), and lists its defeaters ("reasons this claim could be false"), each eliminated by a named trial or
left open. Status becomes SURVEY-DUE when the corpus, model set or eval set hash changes (`forge verify`).
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

from pydantic import BaseModel, Field

INDEP = {"I0": "builder model only (cannot certify)", "I1": "cross-family LLM judge", "I2": "deterministic code / verifier",
         "I3": "intervention with a control"}


class Evidence(BaseModel):
    name: str
    value: str
    passed: bool
    independence: str = "I2"
    artifact: str = ""


class Defeater(BaseModel):
    text: str
    eliminated_by: str = ""  # empty -> open

    @property
    def open(self) -> bool:
        return not self.eliminated_by


class Claim(BaseModel):
    id: str
    text: str
    verdict: str  # SUPPORTED | PARTIAL | NOT SUPPORTED
    evidence: list[Evidence] = Field(default_factory=list)
    defeaters: list[Defeater] = Field(default_factory=list)


class Certificate(BaseModel):
    agent: str
    agent_version: int
    status: str = "VALID"
    hashes: dict[str, str] = Field(default_factory=dict)
    headline: dict = Field(default_factory=dict)
    claims: list[Claim] = Field(default_factory=list)
    scorecard: list[dict] = Field(default_factory=list)
    remaining_failures: list[dict] = Field(default_factory=list)
    blind_spots: list[str] = Field(default_factory=list)
    tools: list[dict] = Field(default_factory=list)
    assumptions: list[str] = Field(default_factory=list)
    prompt_only_requirements: list[str] = Field(default_factory=list)
    census: dict = Field(default_factory=dict)
    notes: list[str] = Field(default_factory=list)

    def defeater_tally(self) -> tuple[int, int]:
        d = [x for c in self.claims for x in c.defeaters]
        return sum(1 for x in d if not x.open), len(d)


def file_hash(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()[:16] if path.exists() else "missing"


def folder_hash(folder: Path) -> str:
    h = hashlib.sha256()
    for p in sorted(Path(folder).rglob("*")):
        if p.is_file() and not p.name.startswith("."):
            h.update(p.name.encode())
            h.update(p.read_bytes())
    return h.hexdigest()[:16]


def frac(p) -> str:
    return f"{p[0]}/{p[1]}" if p and p[1] else "n/a"


def render_md(cert: Certificate) -> str:
    elim, total = cert.defeater_tally()
    icon = {"SUPPORTED": "✅", "PARTIAL": "🟡", "NOT SUPPORTED": "❌"}
    L = [f"# Class Certificate: {cert.agent} (v{cert.agent_version})", "",
         f"**Status: {cert.status}** · corpus `{cert.hashes.get('corpus')}` · evals `{cert.hashes.get('evals')}` · "
         f"models `{cert.hashes.get('models')}`", "",
         f"**Defeaters eliminated: {elim} of {total}** (the rest are listed openly below).", "", "## Headline", "",
         "| Measure | Value |", "|---|---|"]
    for k, v in cert.headline.items():
        L.append(f"| {k} | {v} |")
    L += ["", "## Claims", ""]
    for c in cert.claims:
        L.append(f"### {icon.get(c.verdict, '')} {c.id}: {c.text}  [{c.verdict}]")
        for e in c.evidence:
            L.append(f"- evidence ({e.independence}: {INDEP[e.independence]}): {e.name} = **{e.value}** "
                     f"{'✓' if e.passed else '✗'}" + (f" (`{e.artifact}`)" if e.artifact else ""))
        for d in c.defeaters:
            L.append(f"- defeater: _{d.text}_: " + (f"eliminated by **{d.eliminated_by}**" if d.eliminated_by else "**OPEN**"))
        L.append("")
    L += ["## Scorecard per iteration", "", "| Version | Dev | Sealed | Patch | Label | Real vs sham |", "|---|---|---|---|---|---|"]
    for r in cert.scorecard:
        L.append(f"| v{r['version']} | {r.get('dev', '')} | {r.get('sealed', '')} | {r.get('patch', '')} | {r.get('label', '')} | {r.get('sham', '')} |")
    L += ["", "## What still fails, and why", ""]
    if not cert.remaining_failures:
        L.append("- (no remaining failures on the evaluated cases)")
    for f in cert.remaining_failures:
        L.append(f"- **{f['case']}** [{f['category']}] {f['question'][:110]}: {f['why'][:200]}. **Fix:** {f['fix']}")
    L += ["", "## Blind spots (what these tests cannot see)", ""] + [f"- {b}" for b in cert.blind_spots]
    L += ["", "## Tools", ""] + [f"- **{t['name']}**: {t['decision']} · {t['evidence']}" for t in cert.tools]
    if cert.prompt_only_requirements:
        L += ["", "## Requirements enforced only by prompt text (unverified at runtime)", ""] + [f"- {r}" for r in cert.prompt_only_requirements]
    if cert.assumptions:
        L += ["", "## Assumptions taken (unattended)", ""] + [f"- {a}" for a in cert.assumptions]
    if cert.census:
        c = cert.census
        L += ["", "## Failure census", "",
              f"{c.get('observations')} failure observations, {c.get('types')} distinct signatures, {c.get('singletons')} seen once. " +
              (f"Estimated chance the next failure is a type not seen yet (Good-Turing): **{c.get('p_unseen')}**."
               if c.get("meaningful") else "Too few observations for a meaningful unseen-failure estimate.")]
    if cert.notes:
        L += ["", "## Notes", ""] + [f"- {n}" for n in cert.notes]
    return "\n".join(L)


def verify(run_dir: Path) -> dict:
    """Re-check certificate hashes against the current corpus / evals / model config."""
    cert = Certificate.model_validate_json((run_dir / "certificate.json").read_text())
    meta = json.loads((run_dir / "run_meta.json").read_text())
    now = {"corpus": folder_hash(Path(meta["docs"])), "evals": file_hash(run_dir / "05_evals" / "cases.jsonl"),
           "models": hashlib.sha256((Path(__file__).parent / "models.yaml").read_bytes()).hexdigest()[:16]}
    changed = [k for k, v in now.items() if cert.hashes.get(k) != v]
    status = "VALID" if not changed else ("INVALID" if "evals" in changed else "SURVEY-DUE")
    missing = [e.artifact for c in cert.claims for e in c.evidence if e.artifact and not (run_dir / e.artifact).exists()]
    if missing:
        status = "INVALID"
    return {"status": status, "changed": changed, "missing_artifacts": missing, "recorded": cert.hashes, "now": now}
