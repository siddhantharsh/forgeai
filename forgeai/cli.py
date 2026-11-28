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


def main():
    app()


if __name__ == "__main__":
    main()
