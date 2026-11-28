"""Shipyard: Gradio UI for ForgeAI. Three tabs:
1. Certificates & trials: replay any committed run (no model calls needed)
2. Chat: talk to any produced agent; citations, tool calls and runtime-guard decisions shown alongside
3. Build: brief + documents -> live build log -> new run (needs model API keys)
"""
from __future__ import annotations

import json
import os
import shutil
import threading
import time
from pathlib import Path

import gradio as gr

ROOT = Path(__file__).resolve().parents[2]
RUNS = ROOT / "runs"

CSS = """
.gradio-container {max-width: 1200px !important}
#title h1 {margin-bottom: 0}
.small {font-size: 0.85em; opacity: 0.85}
"""


def list_runs() -> list[str]:
    out = []
    for p in sorted(RUNS.glob("*/certificate.md"), key=lambda p: p.stat().st_mtime, reverse=True):
        out.append(str(p.parent.relative_to(ROOT)))
    return out


def _read(run: str, name: str) -> str:
    p = ROOT / run / name
    return p.read_text() if p.exists() else f"_({name} not produced in this run)_"


def patches_md(run: str) -> str:
    p = ROOT / run / "06_iterations" / "patches.json"
    if not p.exists():
        return "_no optimizer log_"
    recs = json.loads(p.read_text())
    L = ["| Iter | Category | Rationale | Real arm (fixed / broke) | Sham arm (wins-losses, p) | Decision |", "|---|---|---|---|---|---|"]
    for r in recs:
        real = r.get("real") or {}
        sham = r.get("sham") or {}
        L.append(f"| {r['iteration']} | {r['category']} | {r.get('rationale', '')[:70]} | "
                 f"{len(real.get('fixed', []))} / {len(real.get('broke', []))} | "
                 f"{(str(sham.get('wins')) + '-' + str(sham.get('losses')) + ', p=' + str(sham.get('p_one_sided'))) if sham else '-'} | "
                 f"**{r.get('label') or r.get('decision')}**: {r.get('reason', '')[:90]} |")
    L.append("")
    for r in recs:
        L.append(f"<details><summary>iter {r['iteration']} ops</summary>\n\n```json\n{json.dumps(r.get('ops'), indent=1)}\n```\n</details>")
    return "\n".join(L)


def load_run(run: str):
    if not run:
        return [""] * 9
    return (_read(run, "certificate.md"), _read(run, "coverage_card.md"), _read(run, "requirements.md"),
            _read(run, "groundability.md"), _read(run, "leak_trap.md"), _read(run, "mirror.md"),
            _read(run, "kill_matrix_before.md") + "\n\n---\n\n" + _read(run, "kill_matrix_after.md"),
            patches_md(run), _read(run, "build.log"))


# ------------------------------------------------------------------ chat
_RUNNERS: dict[str, object] = {}


def _runner(run: str):
    if run not in _RUNNERS:
        from ..agentdef import AgentDef
        from ..corpus import Corpus
        from ..runtime.runner import Runner

        agent = AgentDef.load(ROOT / run / "agent.yaml")
        folder = Path(agent.corpus_path)
        if not folder.is_absolute():
            folder = ROOT / folder
        corpus = Corpus.from_folder(folder, max_chars=agent.retrieval.chunk_max_chars)
        _RUNNERS[run] = Runner(agent, corpus)
    return _RUNNERS[run]


def chat_fn(message, history, run):
    if not run:
        return history + [{"role": "user", "content": message}, {"role": "assistant", "content": "Pick a run first."}], ""
    r = _runner(run)
    hist = [{"role": m["role"], "content": m["content"]} for m in (history or [])][-6:]
    a = r.answer(message, history=hist, stage="ui_chat")
    head = {"answer": "", "partial": "⚠️ partial · ", "refusal": "🛑 refusal · "}.get(a.status, "")
    reply = head + (f"`{a.refusal_type}` · " if a.refusal_type else "") + a.answer
    if a.handoff:
        reply += f"\n\n→ {a.handoff}"
    why = ["**Claims and citations**"] + [f"- {c.text}  `[{c.chunk_id}]`" for c in a.claims] or ["- (none)"]
    if a.tool_trace:
        why += ["", "**Tool calls**"] + [f"- `{t['name']}` {json.dumps(t['args'])} → {json.dumps(t['output'], default=str)[:200]}" for t in a.tool_trace]
    if a.violations:
        why += ["", "**Runtime guard**"] + [f"- {v.kind}: {v.detail}" for v in a.violations]
    if a.dropped_claims:
        why += ["", "**Dropped (unsupported) claims**"] + [f"- ~~{c.text}~~ `[{c.chunk_id}]`" for c in a.dropped_claims]
    why += ["", f"retrieved: {', '.join(a.retrieved)} · model: `{a.model}`"]
    return history + [{"role": "user", "content": message}, {"role": "assistant", "content": reply}], "\n".join(why)


# ------------------------------------------------------------------ build
_BUILDS: dict[str, dict] = {}


def start_build(brief, files, profile, groq, openrouter, google):
    for k, v in (("GROQ_API_KEY", groq), ("OPENROUTER_API_KEY", openrouter), ("GOOGLE_API_KEY", google)):
        if v and v.strip():
            os.environ[k] = v.strip()
    if not brief or not files:
        return "Provide a brief and at least one document.", ""
    stamp = time.strftime("%Y%m%d-%H%M%S")
    out = RUNS / f"ui-{stamp}"
    docs = out / "docs"
    docs.mkdir(parents=True, exist_ok=True)
    for f in files:
        src = Path(f if isinstance(f, str) else f.name)
        shutil.copy(src, docs / src.name)
    (out / "brief_input.md").write_text(brief)
    state = {"done": False, "error": ""}
    _BUILDS[str(out)] = state

    def work():
        try:
            from ..build import build

            build(out / "brief_input.md", docs, out, unattended=True, profile=profile)
        except Exception as e:  # surfaced in the log panel
            state["error"] = f"{type(e).__name__}: {e}"
        state["done"] = True

    threading.Thread(target=work, daemon=True).start()
    return f"Started build in `{out.relative_to(ROOT)}` (unattended: intake questions take their defaults, logged as assumptions).", str(out)


def poll_build(out):
    if not out:
        return "", gr.update()
    log = Path(out) / "build.log"
    text = log.read_text() if log.exists() else "starting…"
    st = _BUILDS.get(out, {})
    if st.get("error"):
        text += f"\n\nERROR: {st['error']}"
    if st.get("done") and not st.get("error"):
        text += "\n\n✅ done: open it in the Certificates tab."
    return text, gr.update(choices=list_runs())


def app():
    with gr.Blocks(title="ForgeAI Shipyard") as demo:
        gr.Markdown("# ⚓ ForgeAI Shipyard\nBuilds a document-grounded agent from a brief, then puts every claim about it on trial "
                    "against a control: swapped facts, mirrored questions, placebo patches and saboteur agents.", elem_id="title")
        runs = list_runs()
        with gr.Tab("Certificates & trials"):
            run_dd = gr.Dropdown(choices=runs, value=runs[0] if runs else None, label="Run")
            with gr.Tabs():
                with gr.Tab("Certificate"):
                    cert = gr.Markdown()
                with gr.Tab("Coverage card"):
                    cov = gr.Markdown()
                with gr.Tab("Requirements"):
                    req = gr.Markdown()
                with gr.Tab("Groundability"):
                    grd = gr.Markdown()
                with gr.Tab("Leak Trap"):
                    leak = gr.Markdown()
                with gr.Tab("Mirror Questions"):
                    mir = gr.Markdown()
                with gr.Tab("Saboteurs"):
                    kill = gr.Markdown()
                with gr.Tab("Optimizer (sham arm)"):
                    pat = gr.Markdown()
                with gr.Tab("Build log"):
                    blog = gr.Code(language=None)
            outs = [cert, cov, req, grd, leak, mir, kill, pat, blog]
            run_dd.change(load_run, run_dd, outs)
            demo.load(load_run, run_dd, outs)
        with gr.Tab("Chat"):
            with gr.Row():
                chat_run = gr.Dropdown(choices=runs, value=runs[0] if runs else None, label="Agent (run)")
            with gr.Row():
                with gr.Column(scale=3):
                    bot = gr.Chatbot(height=460)
                    msg = gr.Textbox(placeholder="Ask the agent…", show_label=False)
                with gr.Column(scale=2):
                    why = gr.Markdown("_citations, tool calls and runtime-guard decisions appear here_")
            msg.submit(chat_fn, [msg, bot, chat_run], [bot, why]).then(lambda: "", None, msg)
        with gr.Tab("Build"):
            gr.Markdown("Paste a brief, upload documents (PDF, DOCX, TXT, MD, CSV, XLSX, HTML), and build. "
                        "Keys are used only for this session and never stored.")
            brief = gr.Textbox(lines=4, label="Brief")
            files = gr.File(file_count="multiple", label="Documents")
            with gr.Row():
                profile = gr.Radio(["quick", "standard"], value="quick", label="Profile")
            with gr.Accordion("Model API keys (optional if the server already has them)", open=False):
                groq = gr.Textbox(type="password", label="GROQ_API_KEY")
                orr = gr.Textbox(type="password", label="OPENROUTER_API_KEY")
                goo = gr.Textbox(type="password", label="GOOGLE_API_KEY")
            go = gr.Button("Build agent", variant="primary")
            status = gr.Markdown()
            out_dir = gr.State("")
            log = gr.Code(language=None, label="Live build log")
            go.click(start_build, [brief, files, profile, groq, orr, goo], [status, out_dir])
            timer = gr.Timer(3.0)
            timer.tick(poll_build, out_dir, [log, run_dd])
    return demo


def main(port: int = 7860, share: bool = False):
    import inspect

    kw = {}
    params = inspect.signature(gr.Blocks.launch).parameters
    if "css" in params:
        kw["css"] = CSS
    if "theme" in params:
        kw["theme"] = gr.themes.Soft()
    app().launch(server_port=port, share=share, **kw)


if __name__ == "__main__":
    main()
