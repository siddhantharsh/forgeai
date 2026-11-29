"""ForgeAI command line."""
from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path

import typer
from rich.console import Console
from rich.table import Table

app = typer.Typer(add_completion=False, help="ForgeAI: build a document-grounded agent from a brief and put every claim about it on trial.")
con = Console()


@app.command()
def ping():
    """Check which model providers / roles are reachable."""
    from .gateway.llm import Gateway, GatewayError

    gw = Gateway()
    t = Table(title="model reachability")
    for col in ("role", "candidate", "key", "result"):
        t.add_column(col)
    for role, cands in gw.roles.items():
        for c in cands:
            if not gw._key(c.provider):
                t.add_row(role, c.id, "missing", "-")
                continue
            body = {"messages": [{"role": "user", "content": "Reply with the single word: ok"}], "max_tokens": 5, "temperature": 0}
            t0 = time.time()
            try:
                data = gw._post(c, body)
                txt = (data["choices"][0]["message"].get("content") or "").strip()[:20]
                t.add_row(role, c.id, "set", f"[green]{txt!r} {time.time()-t0:.1f}s")
            except Exception as e:
                t.add_row(role, c.id, "set", f"[red]{type(e).__name__}: {str(e)[:70]}")
    con.print(t)


@app.command()
def ingest(docs: Path):
    """Parse a document folder and print the ingestion audit."""
    from .corpus import Corpus

    corpus = Corpus.from_folder(docs)
    con.print_json(json.dumps(corpus.audit_summary(), default=str))


@app.command()
def chat(agent_yaml: Path, docs: Path = typer.Option(None, help="override the corpus folder"),
         question: str = typer.Option(None, "-q", help="ask one question and exit")):
    """Chat with any produced agent definition. Commands: /why, /scope, /quit"""
    from .agentdef import AgentDef
    from .corpus import Corpus
    from .runtime.runner import Runner

    agent = AgentDef.load(agent_yaml)
    folder = docs or Path(agent.corpus_path)
    corpus = Corpus.from_folder(folder, max_chars=agent.retrieval.chunk_max_chars)
    runner = Runner(agent, corpus)
    con.print(f"[bold]{agent.name}[/bold] (v{agent.version}) · {len(corpus.chunks)} chunks · tools: {', '.join(agent.tool_names) or 'none'}")
    con.print(f"[dim]{agent.contract.disclosure}[/dim]")
    last = None
    history: list[dict] = []
    while True:
        q = question if question else con.input("[bold cyan]you> [/]").strip()
        if not q:
            continue
        if q in ("/quit", "/exit"):
            break
        if q == "/scope":
            con.print(agent.scope_summary or "(no scope summary)")
            continue
        if q == "/why":
            if last:
                con.print_json(json.dumps({"retrieved": last.retrieved, "claims": [c.model_dump() for c in last.claims],
                                           "tools": last.tool_trace, "violations": [v.model_dump() for v in last.violations],
                                           "dropped": [c.model_dump() for c in last.dropped_claims],
                                           "retrieval_conf": last.retrieval_conf, "model": last.model}, default=str))
            continue
        ans = runner.answer(q, history=history)
        last = ans
        tag = {"answer": "green", "partial": "yellow", "refusal": "magenta"}.get(ans.status, "white")
        con.print(f"[{tag}]{ans.status}{(' · ' + ans.refusal_type) if ans.refusal_type else ''}[/] {ans.answer}")
        for c in ans.claims:
            con.print(f"  [dim]· {c.text}  [{c.chunk_id}][/dim]")
        if ans.handoff:
            con.print(f"  [dim]→ {ans.handoff}[/dim]")
        if ans.violations:
            con.print(f"  [red dim]runtime guard: {', '.join(v.kind for v in ans.violations)}[/red dim]")
        history += [{"role": "user", "content": q}, {"role": "assistant", "content": ans.answer}]
        if question:
            break


@app.command()
def build(brief: Path = typer.Option(..., help="brief text file"), docs: Path = typer.Option(..., help="document folder"),
          out: Path = typer.Option(None, help="run directory (default runs/<docs-name>-<time>)"),
          unattended: bool = typer.Option(False, help="take defaults for all intake questions"),
          profile: str = typer.Option("standard", help="light | quick | standard (light: fewest tests, quickest)"),
          fresh: bool = typer.Option(False, help="ignore checkpoints"),
          stop_after: str = typer.Option(None, help="intake | evals"),
          today: str = typer.Option(None, help="pin today's date YYYY-MM-DD for reproducible runs"),
          checkpoint: bool = typer.Option(False, help="pause for the requester to approve/edit requirements"),
          budget_tokens: int = typer.Option(None, help="token budget: no new fix round past it, or after one gains nothing"),
          budget_minutes: float = typer.Option(None, help="time budget, same rule"),
          provider: str = typer.Option(None, help="use a hosted provider instead of models.yaml: groq | cerebras | openrouter | google | mistral"),
          model: str = typer.Option(None, help="with --provider: the model that answers and builds"),
          grader: str = typer.Option(None, help="with --provider: the model that grades (a different one is better)")):
    """Build, test and certify an agent from a brief and a folder of documents."""
    import datetime as dt
    from .build import build as do_build

    out = out or Path("runs") / f"{docs.name}-{time.strftime('%Y%m%d-%H%M')}"
    d = dt.date.fromisoformat(today) if today else None
    gw = None
    if provider:
        from .gateway.choice import gateway_for

        try:
            gw = gateway_for(provider, model or "", grader or "")  # the key comes from .env
        except ValueError as e:
            raise typer.BadParameter(str(e))
    res = do_build(brief, docs, out, unattended=unattended, profile="fleet" if profile == "light" else profile,
                   resume=not fresh, today=d, stop_after=stop_after, gw=gw, human_checkpoint=checkpoint,
                   budget_tokens=budget_tokens, budget_minutes=budget_minutes)
    con.print(f"[bold green]done[/] → {res.get('run_dir', out)}")


@app.command()
def verify(run_dir: Path):
    """Re-check a run's Class Certificate against the current documents, eval set and model config."""
    from .certificate import verify as do_verify

    res = do_verify(run_dir)
    color = {"VALID": "green", "SURVEY-DUE": "yellow", "INVALID": "red"}[res["status"]]
    con.print(f"[bold {color}]{res['status']}[/]" + (f" · changed: {', '.join(res['changed'])}" if res["changed"] else ""))
    if res["missing_artifacts"]:
        con.print(f"[red]missing evidence artifacts: {res['missing_artifacts']}")


@app.command()
def resurvey(run_dir: Path, docs: Path = typer.Option(..., help="the changed document folder"),
             today: str = typer.Option(None, help="pin today's date YYYY-MM-DD")):
    """Regression mode: documents changed -> re-run the old eval set against the regenerated agent and classify breaks."""
    import datetime as dt
    from .gateway.llm import gateway
    from .resurvey import resurvey as do_resurvey

    r = do_resurvey(run_dir, docs, gateway(), today=dt.date.fromisoformat(today) if today else None)
    con.print(r["counts"])
    con.print(f"→ {run_dir / 'resurvey' / 'resurvey.md'}")


@app.command()
def compare(run_dir: Path, human: Path = typer.Option(..., help="hand-written agent definition (yaml)"),
            today: str = typer.Option(None, help="pin today's date YYYY-MM-DD")):
    """Factory vs human baseline: run a hand-written agent through the same evals and trials."""
    import datetime as dt
    from .compare import compare as do_compare
    from .gateway.llm import gateway

    r = do_compare(run_dir, human, gateway(), today=dt.date.fromisoformat(today) if today else None)
    con.print(f"factory {r['factory']['passed']}/{r['factory']['n']} vs human {r['human']['passed']}/{r['human']['n']} → {run_dir / 'compare_human.md'}")


@app.command()
def fleet(names: list[str] = typer.Argument(None, help="subset of fleet briefs (default: all)"),
          out: Path = typer.Option(Path("runs/fleet"), help="output folder"),
          today: str = typer.Option(None, help="pin today's date YYYY-MM-DD")):
    """Brief Fleet: run the factory unattended on unrelated domains and check factory-level invariants."""
    import datetime as dt
    from .fleet import run_fleet
    from .gateway.llm import gateway

    run_fleet(names or None, gateway(), out, today=dt.date.fromisoformat(today) if today else None)
    con.print(f"→ {out / 'report.md'}")


@app.command()
def ui(port: int = 7860, classic: bool = typer.Option(False, help="the Gradio version of the UI")):
    """Launch the web app (landing page, results, chat, build, install guide) on this machine."""
    if classic:
        from .ui.shipyard import main as ui_main
    else:
        from .web.server import main as ui_main

    ui_main(port=port)


def main():
    app()


if __name__ == "__main__":
    main()
