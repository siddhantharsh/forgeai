"""`forge build`: brief + documents -> requirements -> agent -> evals -> trials -> controlled optimizer -> certificate.

Each stage checkpoints to the run directory, so an interrupted run resumes where it stopped (`--resume`).
"""
from __future__ import annotations

import datetime as dt
import json
import time
from pathlib import Path
from typing import Callable

from rich.console import Console

from .agentdef import AgentDef
from .corpus import Corpus
from .evals.generate import EvalGenerator
from .evals.schema import EvalCase, FunnelRow
from .gateway.llm import Gateway, gateway
from .generate.agent import enforcement_map, generate_agent
from .intake import (BriefSpec, CapCoverage, IntakeQuestion, ProbedQ, Requirements, ask_questions, compile_requirements,
                     coverage, coverage_card, parse_brief, plan_questions, requirements_md, user_view_questions)
from .ledger import Fact, build_ledger, load_ledger, save_ledger

con = Console()


class Run:
    def __init__(self, out: Path, resume: bool = True):
        self.dir = out
        self.dir.mkdir(parents=True, exist_ok=True)
        self.resume = resume
        self.t0 = time.time()
        self.log_lines: list[str] = []
        if not resume:  # a fresh build starts a fresh log; a resumed one appends to the interrupted run's
            self.p("build.log").unlink(missing_ok=True)

    def p(self, name: str) -> Path:
        return self.dir / name

    def has(self, name: str) -> bool:
        return self.resume and self.p(name).exists()

    def write(self, name: str, obj):
        path = self.p(name)
        path.parent.mkdir(parents=True, exist_ok=True)
        if isinstance(obj, str):
            path.write_text(obj)
        else:
            path.write_text(json.dumps(obj, indent=2, default=lambda o: o.model_dump() if hasattr(o, "model_dump") else str(o)))

    def read(self, name: str):
        return json.loads(self.p(name).read_text())

    def log(self, msg: str):
        line = f"[{time.time() - self.t0:6.0f}s] {msg}"
        self.log_lines.append(line)
        con.print(line)
        with open(self.p("build.log"), "a") as f:
            f.write(line + "\n")


def console_asker(q: IntakeQuestion) -> int | None:
    con.print(f"\n[bold yellow]{q.id}[/] [dim]({q.kind}; why: {q.why})[/]\n{q.scenario}")
    for i, o in enumerate(q.options):
        con.print(f"  ({chr(97 + i)}) {o}" + ("  [green]← default[/]" if i == q.default else ""))
    raw = con.input("choose [Enter = default]: ").strip().lower()
    if not raw:
        return q.default
    idx = ord(raw[0]) - 97
    return idx if 0 <= idx < len(q.options) else q.default


def groundability_md(caps: list[CapCoverage], probed: list[ProbedQ], req: Requirements) -> str:
    L = ["# Groundability guard", "",
         "Every capability the brief promised, checked against the documents *before* building, using questions written "
         "by a model that never saw the documents.", ""]
    block = [c for c in caps if c.status == "missing"]
    L.append(f"**Blocking gaps:** {len(block)}" + (" (the agent will refuse and hand off for these)" if block else ""))
    for c in block:
        qs = [p.question for p in probed if p.capability_id == c.capability.id][:3]
        L.append(f"- 🔴 **{c.capability.phrase}**: {c.reason}")
        L.append(f"  - documents to request: a source that covers \"{c.capability.phrase}\"; it would unlock e.g. " +
                 "; ".join(f"\"{q}\"" for q in qs))
    part = [c for c in caps if c.status == "partial"]
    if part:
        L += ["", "**Partially covered:**"] + [f"- 🟡 {c.capability.phrase}: {c.reason}" for c in part]
    miss_q = [p for p in probed if p.verdict == "missing"]
    if miss_q:
        L += ["", "**Realistic user questions the documents cannot answer** (these become refusal tests):"]
        L += [f"- \"{p.question}\": missing {p.missing_info[:100]}" for p in miss_q[:10]]
    return "\n".join(L)


def checkpoint(run: "Run", req: Requirements) -> Requirements:
    """Human checkpoint (stretch): the requester approves or edits the requirements before generation proceeds.
    Edits to requirements.json are validated, diffed and logged; the edited version is what gets compiled."""
    path = run.p("02_intake/requirements.json")
    before = path.read_text()
    con.print(f"\n[bold yellow]Human checkpoint[/]: review [bold]{run.p('requirements.md')}[/] "
              f"(and edit [bold]{path}[/] if needed). Press Enter to approve, or type 'edit' after saving your edits.")
    ans = con.input("approve / edit> ").strip().lower()
    if ans.startswith("e"):
        try:
            req2 = Requirements.model_validate_json(path.read_text())
        except Exception as e:
            con.print(f"[red]edited requirements are invalid ({e}); keeping the original[/]")
            path.write_text(before)
            return req
        import difflib

        diff = "\n".join(difflib.unified_diff(before.splitlines(), path.read_text().splitlines(), "generated", "edited", lineterm=""))
        run.write("02_intake/checkpoint_diff.txt", diff or "(no changes)")
        req2.assumptions.append("requirements reviewed and edited by the requester at the human checkpoint")
        run.write("requirements.md", requirements_md(req2))
        run.log(f"checkpoint: requester edited the requirements ({diff.count(chr(10)) if diff else 0} diff lines)")
        return req2
    req.assumptions.append("requirements approved unchanged by the requester at the human checkpoint")
    run.log("checkpoint: requirements approved")
    return req


def build(brief_path: Path, docs: Path, out: Path, *, unattended: bool = False, profile: str = "standard",
          resume: bool = True, gw: Gateway | None = None, asker: Callable | None = None, today: dt.date | None = None,
          stop_after: str | None = None, human_checkpoint: bool = False, budget_tokens: int | None = None,
          budget_minutes: float | None = None) -> dict:
    gw = gw or gateway()
    project = Path(__file__).resolve().parents[1]
    if Path.cwd().resolve() == project and Path(docs).resolve().is_relative_to(project):
        docs = Path(docs).resolve().relative_to(project)  # portable: no machine-specific paths in the artifacts
    run = Run(out, resume)
    brief = brief_path.read_text().strip()
    run.write("brief.md", brief)
    run.log(f"ForgeAI build · profile={profile} · unattended={unattended} · docs={docs}")

    # 0. ingest
    corpus = Corpus.from_folder(docs)
    run.write("00_ingest/audit.json", corpus.audit_summary())
    run.write("00_ingest/chunks.jsonl", "\n".join(c.model_dump_json() for c in corpus.chunks))
    s = corpus.audit_summary()
    run.log(f"ingest: {s['documents_ingested']} docs, {s['chunks']} chunks, pages {s['page_status']}, "
            f"{len(s['hygiene'])} hygiene findings")
    for pr in s["problems"]:
        run.log(f"  ⚠ {pr['filename']} p{pr.get('page')}: {pr['status']}: {pr['detail'][:90]}")

    # 1. ledger
    if run.has("01_ledger/facts.jsonl"):
        facts = load_ledger(run.p("01_ledger/facts.jsonl"))
    else:
        facts = build_ledger(corpus, gw)
        run.p("01_ledger").mkdir(exist_ok=True)
        save_ledger(facts, run.p("01_ledger/facts.jsonl"))
    run.log(f"ledger: {len(facts)} facts ({sum(f.verified for f in facts)} quote-verified)")

    # 2. brief + doc-blind user view + coverage (groundability guard input)
    if run.has("02_intake/brief_spec.json"):
        spec = BriefSpec.model_validate(run.read("02_intake/brief_spec.json"))
        probed = [ProbedQ.model_validate(x) for x in run.read("02_intake/user_view.json")]
        caps = [CapCoverage.model_validate(x) for x in run.read("02_intake/capabilities.json")]
    else:
        spec = parse_brief(brief, gw)
        uqs = user_view_questions(spec, gw, n=18 if profile == "standard" else 14)
        probed, caps = coverage(spec, uqs, corpus, gw)
        run.write("02_intake/brief_spec.json", spec)
        run.write("02_intake/user_view.json", probed)
        run.write("02_intake/capabilities.json", caps)
    run.log(f"intake: {len(spec.capabilities)} capabilities requested; doc-blind user questions: {len(probed)} "
            f"({sum(p.verdict == 'covered' for p in probed)} covered / {sum(p.verdict == 'partial' for p in probed)} partial / "
            f"{sum(p.verdict == 'missing' for p in probed)} missing)")
    for c in caps:
        run.log(f"  {c.status:8s} {c.capability.phrase}  ({c.reason})")

    # 3. questions (<=5) + requirements
    if run.has("02_intake/requirements.json"):
        req = Requirements.model_validate(run.read("02_intake/requirements.json"))
    else:
        qs = plan_questions(spec, caps, probed, corpus, facts)
        assumptions = ask_questions(qs, None if unattended else (asker or console_asker))
        req = compile_requirements(spec, caps, qs, probed, corpus, assumptions)
        run.write("02_intake/requirements.json", req)
        run.write("requirements.md", requirements_md(req))
        run.write("coverage_card.md", coverage_card(caps, probed, corpus))
        run.write("groundability.md", groundability_md(caps, probed, req))
    run.log(f"requirements: {len(req.requirements)} ({len(req.by_kind('must_answer'))} must-answer, "
            f"{len(req.by_kind('must_refuse'))} must-refuse); questions asked: {len(req.questions)}; "
            f"assumptions: {len(req.assumptions)}")
    if human_checkpoint and not unattended:
        req = checkpoint(run, req)
        run.write("02_intake/requirements.json", req)
    if stop_after == "intake":
        return {"run_dir": str(out)}

    # 4. agent v0
    if run.has("04_agent/agent_v0.yaml"):
        agent = AgentDef.load(run.p("04_agent/agent_v0.yaml"))
    else:
        agent = generate_agent(spec, req, corpus, probed, name=f"{spec.purpose[:70]}")
        agent.brief = brief
        run.p("04_agent").mkdir(exist_ok=True)
        agent.save(run.p("04_agent/agent_v0.yaml"))
        run.write("04_agent/enforcement.json", enforcement_map(req))
    run.log(f"agent v0: {len(agent.prompt.all_bullets())} prompt bullets ({agent.prompt.length()} chars), "
            f"tools proposed: {sorted(agent.tool_names) or 'none'}")

    # 5. evals
    if run.has("05_evals/cases.jsonl"):
        cases = [EvalCase.model_validate_json(l) for l in run.p("05_evals/cases.jsonl").read_text().splitlines() if l]
        funnel = [FunnelRow.model_validate(x) for x in run.read("05_evals/funnel.json")]
    else:
        gen = EvalGenerator(corpus, facts, req, probed, gw, tools=agent.tool_names, today=today)
        cases, funnel = gen.generate(profile)
        run.p("05_evals").mkdir(exist_ok=True)
        run.write("05_evals/cases.jsonl", "\n".join(c.model_dump_json() for c in cases))
        run.write("05_evals/funnel.json", funnel)
        from .evals.oracle import oracle_md

        run.write("policy_oracle.md", oracle_md(getattr(gen, "oracle_tables", [])))
    by_cat = {}
    for c in cases:
        by_cat[c.category] = by_cat.get(c.category, 0) + 1
    run.log(f"evals: {len(cases)} cases (dev {sum(c.split == 'dev' for c in cases)} / sealed "
            f"{sum(c.split == 'sealed' for c in cases)}) · {by_cat}")
    run.write("meter.json", gw.meter_report())
    if stop_after == "evals":
        return {"run_dir": str(out)}

    from .pipeline_tail import tail

    return tail(run, gw, corpus, facts, spec, req, probed, caps, agent, cases, funnel, profile=profile, today=today,
                budget_tokens=budget_tokens, budget_s=budget_minutes * 60 if budget_minutes else None)
