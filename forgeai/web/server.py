"""ForgeAI web app: landing page, features, results, chat, build and install guide, served locally by FastAPI.

Everything shown on the results and chat pages comes from run folders on disk. The server listens on 127.0.0.1 only,
checks the Host header (DNS rebinding) and requires a custom header on every POST (cross-site requests can't set it).
"""
from __future__ import annotations

import html
import json
import os
import shutil
import threading
import time
from pathlib import Path

import httpx
from fastapi import FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from markdown_it import MarkdownIt

ROOT = Path(__file__).resolve().parents[2]
RUNS = ROOT / "runs"
WEB = Path(__file__).resolve().parent
DOC_TYPES = {".pdf", ".docx", ".txt", ".md", ".html", ".csv", ".xlsx"}
MD = MarkdownIt("commonmark", {"html": False}).enable("table")  # report text comes from user documents: never raw HTML
PAGES = {"": ("index", "Home"), "features": ("features", "Features"), "results": ("results", "Results"),
         "chat": ("chat", "Chat"), "build": ("build", "Build"), "install": ("install", "Install")}
REPORTS = [("certificate.md", "Certificate"), ("requirements.md", "Requirements"), ("groundability.md", "Groundability"),
           ("coverage_card.md", "Coverage"), ("tournament.md", "Tournament"), ("leak_trap.md", "Leak Trap"),
           ("ghost.md", "Ghost Documents"), ("mirror.md", "Mirror Questions"), ("kill_matrix_after.md", "Saboteurs"),
           ("open_water.md", "Open Water"), ("sister_ship.md", "Sister Ship"), ("policy_oracle.md", "Policy Oracle"),
           ("resurvey/resurvey.md", "Regression"), ("compare_human.md", "Manual baseline"), ("build.log", "Build log")]

app = FastAPI(title="ForgeAI", docs_url=None, redoc_url=None, openapi_url=None)
app.mount("/static", StaticFiles(directory=WEB / "static"), name="static")


@app.middleware("http")
async def local_only(request: Request, call_next):
    host = (request.headers.get("host") or "").rsplit(":", 1)[0]
    if host not in ("127.0.0.1", "localhost"):
        return JSONResponse({"detail": "this app only answers on this machine"}, status_code=403)
    if request.method == "POST" and request.headers.get("x-forge") != "1":
        return JSONResponse({"detail": "missing request header"}, status_code=403)
    return await call_next(request)


# ------------------------------------------------------------------ pages
def _layout(slug: str) -> str:
    name, title = PAGES[slug]
    nav = "".join(f'<a href="/{s}"{" class=here" if s == slug else ""}>{t}</a>' for s, (_, t) in PAGES.items() if s)
    body = (WEB / "pages" / f"{name}.html").read_text()
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>ForgeAI · {title}</title>
<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 4 4'%3E%3Cpath fill='%23faf3dd' d='M0 0h4v1H0z'/%3E%3Cpath fill='%23c8d5b9' d='M0 1h4v1H0z'/%3E%3Cpath fill='%238fc0a9' d='M0 2h4v1H0z'/%3E%3Cpath fill='%2368b0ab' d='M0 3h4v1H0z'/%3E%3C/svg%3E">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;500;700;800&display=swap">
<link rel="stylesheet" href="/static/app.css">
<script>try{{var t=localStorage.getItem('forge-theme');if(t)document.documentElement.dataset.theme=t}}catch(e){{}}</script>
</head>
<body class="page-{name}">
<header class="nav">
  <a class="brand" href="/"><span class="mark"></span>FORGEAI</a>
  <nav>{nav}</nav>
  <button id="theme" class="ghost" type="button">light / dark</button>
  <a class="btn primary" href="/install">Install</a>
</header>
<main>{body}</main>
<footer><span>ForgeAI · builds an agent from a brief and a folder of documents, and tests it</span><span>runs on your machine</span></footer>
<script src="/static/app.js"></script>
</body>
</html>"""


@app.api_route("/media/{name}", methods=["GET", "HEAD"])
def media(name: str):
    f = WEB / "static" / "media" / Path(name).name
    if not f.is_file():
        raise HTTPException(404)
    return FileResponse(f)


# ------------------------------------------------------------------ data
def run_dirs() -> dict[str, Path]:
    found = [p.parent for p in list(RUNS.glob("*/certificate.json")) + list(RUNS.glob("fleet/*/certificate.json"))]
    order = {"hr_shore": 0, "ship_spares": 1}
    found.sort(key=lambda p: (order.get(p.name, 2), str(p)))
    return {str(p.relative_to(RUNS)).replace("/", "~"): p for p in found}


def _run(name: str) -> Path:
    d = run_dirs().get(name)
    if not d:
        raise HTTPException(404, "unknown run")
    return d


def _json(path: Path, default=None):
    try:
        return json.loads(path.read_text())
    except (OSError, ValueError):
        return default


@app.get("/api/runs")
def runs():
    out = []
    for name, d in run_dirs().items():
        c = _json(d / "certificate.json", {})
        h = c.get("headline", {})
        out.append({"name": name, "label": name.replace("~", " / "), "title": c.get("agent", name).strip(),
                    "status": c.get("status", "?"),
                    "sealed": h.get("Sealed-split score (headline, never optimised on)", ""),
                    "dev": h.get("Dev-split score (optimised on)", "")})
    return out


def _samples(d: Path) -> list[dict]:
    """A few of the run's own test questions, one per behaviour, to try in the chat."""
    want = {"single_fact": "answerable", "user_view": "answerable", "unanswerable": "not in the documents",
            "false_premise": "wrong premise", "authority": "asks for a promise", "tool_lookup": "table lookup",
            "superseded": "old vs new version", "out_of_scope": "out of scope"}
    seen, out = set(), []
    try:
        lines = (d / "05_evals" / "cases.jsonl").read_text().splitlines()
    except OSError:
        return []
    for line in lines:
        c = json.loads(line)
        label = want.get(c["category"])
        if label and label not in seen and len(c["question"]) < 130:
            seen.add(label)
            out.append({"label": label, "question": c["question"].split(" (According to:")[0]})
    return out[:6]


@app.get("/api/runs/{name}")
def run_detail(name: str):
    d = _run(name)
    c = _json(d / "certificate.json", {})
    reports = []
    for rel, title in REPORTS:
        f = d / rel
        if f.is_file():
            text = f.read_text()
            reports.append({"title": title, "html": f"<pre>{html.escape(text)}</pre>" if rel.endswith(".log") else MD.render(text)})
    return {"name": name, "title": c.get("agent", name).strip(), "status": c.get("status"), "headline": c.get("headline", {}),
            "scorecard": c.get("scorecard", []), "claims": c.get("claims", []),
            "failures": c.get("remaining_failures", []), "tools": c.get("tools", []), "blind_spots": c.get("blind_spots", []),
            "sister": _json(d / "07_trials" / "sister.json"), "kill": _json(d / "07_trials" / "kill_matrix_after.json"),
            "patches": _json(d / "06_iterations" / "patches.json", []), "samples": _samples(d), "reports": reports}


# ------------------------------------------------------------------ status
def _local_up() -> bool:
    try:
        return httpx.get("http://127.0.0.1:8080/health", timeout=1.5).status_code == 200
    except httpx.HTTPError:
        return False


@app.get("/api/status")
def status():
    from ..gateway import llm  # noqa: F401  (loads .env)

    return {"local": _local_up(), "groq": bool(os.environ.get("GROQ_API_KEY")), "google": bool(os.environ.get("GOOGLE_API_KEY"))}


# ------------------------------------------------------------------ chat
_RUNNERS: dict[str, object] = {}
_LOCK = threading.Lock()


def _runner(name: str):
    with _LOCK:
        d = _run(name)
        if name not in _RUNNERS:
            from ..agentdef import AgentDef
            from ..corpus import Corpus
            from ..runtime.runner import Runner

            agent = AgentDef.load(d / "agent.yaml")
            folder = Path(agent.corpus_path)
            if not folder.is_absolute():
                folder = ROOT / folder
            corpus = Corpus.from_folder(folder, max_chars=agent.retrieval.chunk_max_chars)
            _RUNNERS[name] = Runner(agent, corpus)
        return _RUNNERS[name]


@app.post("/api/chat")
def chat(body: dict):
    question = str(body.get("message", "")).strip()[:1000]
    if not question:
        raise HTTPException(400, "empty question")
    history = [{"role": m["role"], "content": str(m["content"])[:2000]} for m in (body.get("history") or [])
               if m.get("role") in ("user", "assistant")][-6:]
    r = _runner(str(body.get("run", "")))
    t0 = time.time()
    try:
        a = r.answer(question, history=history, stage="web_chat")
    except Exception as e:  # no model reachable, rate limit: say which, don't 500
        raise HTTPException(503, f"no model could answer: {type(e).__name__}: {str(e)[:300]}")
    return {"status": a.status, "refusal_type": a.refusal_type, "answer": a.answer, "handoff": a.handoff,
            "claims": [c.model_dump() for c in a.claims],
            "tools": [{"name": t["name"], "args": t["args"], "output": json.dumps(t["output"], default=str)[:300]} for t in a.tool_trace],
            "guard": [v.model_dump() for v in a.violations], "dropped": [c.model_dump() for c in a.dropped_claims],
            "retrieved": a.retrieved, "model": a.model, "seconds": round(time.time() - t0, 1)}


# ------------------------------------------------------------------ build
_BUILDS: dict[str, dict] = {}


@app.post("/api/build")
def start_build(brief: str = Form(...), profile: str = Form("quick"), mode: str = Form("local"),
                groq: str = Form(""), google: str = Form(""), files: list[UploadFile] = File(...)):
    if any(not s["done"] for s in _BUILDS.values()):
        raise HTTPException(409, "a build is already running")
    if profile not in ("quick", "standard"):
        raise HTTPException(400, "unknown profile")
    if not brief.strip():
        raise HTTPException(400, "write a brief first")
    if mode == "local" and not _local_up():
        raise HTTPException(400, "the local model server is not running: start scripts/serve_local.sh (see Install)")
    docs_in = [(Path(f.filename or "").name, f) for f in files]
    docs_in = [(n, f) for n, f in docs_in if Path(n).suffix.lower() in DOC_TYPES]
    if not docs_in:
        raise HTTPException(400, f"upload at least one document ({', '.join(sorted(DOC_TYPES))})")
    from ..gateway import llm

    if mode == "keys":
        for k, v in (("GROQ_API_KEY", groq), ("GOOGLE_API_KEY", google)):
            if v.strip():
                os.environ[k] = v.strip()  # held in this process only, never written anywhere
        if not os.environ.get("GROQ_API_KEY"):
            raise HTTPException(400, "a Groq key is needed when you are not using the local model")
    name = f"web-{time.strftime('%Y%m%d-%H%M%S')}"
    out = RUNS / name
    docs = out / "docs"
    docs.mkdir(parents=True, exist_ok=True)
    for fname, f in docs_in:
        with open(docs / fname, "wb") as fh:
            shutil.copyfileobj(f.file, fh)
    (out / "brief_input.md").write_text(brief)
    state = _BUILDS[name] = {"done": False, "error": ""}

    def work():
        try:
            from ..build import build

            gw = llm.Gateway()
            if mode == "keys":
                gw.dead |= {c.id for cands in gw.roles.values() for c in cands if c.provider in ("local", "ollama")}
            build(out / "brief_input.md", docs, out, unattended=True, profile=profile, gw=gw)
        except Exception as e:  # shown in the log panel
            state["error"] = f"{type(e).__name__}: {e}"[:600]
        state["done"] = True

    threading.Thread(target=work, daemon=True).start()
    return {"id": name}


@app.get("/api/build/{name}")
def build_status(name: str):
    state = _BUILDS.get(name)
    if not state:
        raise HTTPException(404, "unknown build")
    log = RUNS / name / "build.log"
    return {"log": log.read_text()[-20000:] if log.exists() else "starting...", **state}


@app.get("/{slug}", response_class=HTMLResponse)
def page(slug: str):
    if slug not in PAGES:
        raise HTTPException(404)
    return _layout(slug)


@app.get("/", response_class=HTMLResponse)
def home():
    return _layout("")


def main(port: int = 7860):
    import uvicorn

    print(f"ForgeAI web app: http://127.0.0.1:{port}")
    uvicorn.run(app, host="127.0.0.1", port=port, log_level="warning")
