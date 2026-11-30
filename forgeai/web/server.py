"""ForgeAI web app: landing page, features, results, chat, build and install guide, served locally by FastAPI.

Everything shown on the results and chat pages comes from run folders on disk. The server listens on 127.0.0.1 only,
checks the Host header (DNS rebinding) and requires a custom header on every POST (cross-site requests can't set it).
"""
from __future__ import annotations

import base64
import hashlib
import html
import io
import json
import os
import re
import shutil
import threading
import time
import zipfile
from pathlib import Path

import httpx
import yaml
from fastapi import Depends, FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from markdown_it import MarkdownIt

from . import auth

ROOT = Path(__file__).resolve().parents[2]
RUNS = ROOT / "runs"
WEB = Path(__file__).resolve().parent
DOC_TYPES = {".pdf", ".docx", ".txt", ".md", ".html", ".csv", ".xlsx"}
MD = MarkdownIt("commonmark", {"html": False}).enable("table")  # report text comes from user documents: never raw HTML
PAGES = {"": ("index", "Home"), "features": ("features", "Features"), "results": ("results", "Results"),
         "chat": ("chat", "Chat"), "build": ("build", "Build"), "install": ("install", "Install"), "account": ("account", "Account")}
REPORTS = [("certificate.md", "Certificate"), ("requirements.md", "Requirements"), ("groundability.md", "Groundability"),
           ("coverage_card.md", "Coverage"), ("tournament.md", "Tournament"), ("leak_trap.md", "Leak Trap"),
           ("ghost.md", "Ghost Documents"), ("mirror.md", "Mirror Questions"), ("kill_matrix_after.md", "Saboteurs"),
           ("open_water.md", "Open Water"), ("sister_ship.md", "Sister Ship"), ("policy_oracle.md", "Policy Oracle"),
           ("resurvey/resurvey.md", "Regression"), ("compare_human.md", "Manual baseline"), ("build.log", "Build log")]

app = FastAPI(title="ForgeAI", docs_url=None, redoc_url=None, openapi_url=None)

THEME_SCRIPT = "try{var t=localStorage.getItem('forge-theme');if(t)document.documentElement.dataset.theme=t}catch(e){}"
KEY_SHAPES = re.compile(r"(gsk_|csk-|sk-or-v1-|sk-|AIza|hf_)[A-Za-z0-9_\-*]{8,}")


def scrub(text: str, *keys: str) -> str:
    """Remove API keys from text before it reaches a browser or a log (some providers echo them in error messages)."""
    for k in keys:
        if k and len(k) > 8:
            text = text.replace(k, "[your key]")
    return KEY_SHAPES.sub("[a key]", text)


def _security_headers() -> dict[str, str]:
    theme = base64.b64encode(hashlib.sha256(THEME_SCRIPT.encode()).digest()).decode()
    csp = ("default-src 'self'; "
           f"script-src 'self' https://www.gstatic.com 'sha256-{theme}'; "
           "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; font-src 'self' https://fonts.gstatic.com; "
           "img-src 'self' data:; media-src 'self'; "
           "connect-src 'self' https://identitytoolkit.googleapis.com https://securetoken.googleapis.com https://www.gstatic.com; "
           "object-src 'none'; frame-ancestors 'none'; base-uri 'self'; form-action 'self'")
    headers = {"Content-Security-Policy": csp, "X-Content-Type-Options": "nosniff", "X-Frame-Options": "DENY",
               "Referrer-Policy": "same-origin"}
    if auth.public():
        headers["Strict-Transport-Security"] = "max-age=31536000"
    return headers
app.mount("/static", StaticFiles(directory=WEB / "static"), name="static")


@app.middleware("http")
async def local_only(request: Request, call_next):
    if request.url.path == "/healthz":  # platform health checks come with an internal host name
        return JSONResponse({"ok": True})
    host = (request.headers.get("host") or "").rsplit(":", 1)[0]
    allowed = {"127.0.0.1", "localhost"}
    if auth.public():  # the platform tells us our public name
        allowed |= {os.environ.get("RENDER_EXTERNAL_HOSTNAME", ""), *os.environ.get("FORGE_HOSTS", "").split(",")} - {""}
    if host not in allowed:
        return JSONResponse({"detail": "this app only answers on this machine"}, status_code=403)
    if request.method == "POST" and request.headers.get("x-forge") != "1":
        return JSONResponse({"detail": "missing request header"}, status_code=403)
    response = await call_next(request)
    response.headers.update(_security_headers())
    return response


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
<script>{THEME_SCRIPT}</script>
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
def visible(d: Path, uid: str | None) -> bool:
    """A run built on the website belongs to whoever built it; the committed demo runs are everyone's."""
    owner = d / "owner"
    return (not owner.exists() or (uid is not None and owner.read_text() == uid)
            or (auth.config() is None and not auth.public()))


def _viewer(request: Request) -> str | None:
    """Like auth.user, but reading results does not require signing in."""
    try:
        return auth.user(request)
    except HTTPException:
        return None


def run_dirs() -> dict[str, Path]:
    found = [p.parent for p in list(RUNS.glob("*/certificate.json")) + list(RUNS.glob("fleet/*/certificate.json"))]
    order = {"hr_shore": 0, "ship_spares": 1}
    found.sort(key=lambda p: (order.get(p.name, 2), str(p)))
    return {str(p.relative_to(RUNS)).replace("/", "~"): p for p in found}


def _run(name: str, uid: str | None = None) -> Path:
    d = run_dirs().get(name)
    if not d or not visible(d, uid):
        raise HTTPException(404, "unknown run")
    return d


def _json(path: Path, default=None):
    try:
        return json.loads(path.read_text())
    except (OSError, ValueError):
        return default


HOW_TO_RUN = """Your ForgeAI agent
==================

agent.yaml      the agent: instructions, search settings, tools and answer format
docs/           the documents it answers from
certificate.md  what was tested, what held and what is still open
requirements.md, 05_evals/, 06_iterations/ and the other reports: the full record of the build

To run it
---------
1. Install ForgeAI (Python 3.11 or 3.12):
       git clone https://github.com/siddhantharsh/forgeai
       cd forgeai
       uv venv --python 3.12 && source .venv/bin/activate
       uv pip install -e .
       cp .env.example .env        and put your GROQ_API_KEY in .env (a free key is enough to chat)
2. Unzip this folder, go into it, and start chatting:
       cd path/to/this/folder
       forge chat agent.yaml --docs docs

A local model also works (see the install guide). The agent was tested with the models listed in certificate.md; other
models can answer differently, so those scores do not carry over to them.
"""


@app.get("/api/runs/{name}/download")
def download(name: str, uid: str | None = Depends(_viewer)):
    """Everything needed to take an agent away: its definition, its documents, its test record and how to run it.
    A run built on the website is only given to the person who built it."""
    d = _run(name, uid)
    safe = re.sub(r"[^A-Za-z0-9_-]+", "-", name)
    base = f"forgeai-agent-{safe}/"
    agent = yaml.safe_load((d / "agent.yaml").read_text())
    docs = Path(agent.get("corpus_path") or "")
    docs = docs if docs.is_absolute() else ROOT / docs
    agent["corpus_path"] = "docs"
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for f in sorted(d.rglob("*")):
            rel = f.relative_to(d)
            if f.is_symlink() or not f.is_file() or rel.parts[0] == "docs" or rel.as_posix() in ("agent.yaml", "owner"):
                continue
            if rel.name == "build.log":
                z.writestr(base + rel.as_posix(), scrub(f.read_text()))
            else:
                z.write(f, base + rel.as_posix())
        if docs.is_dir():
            for f in sorted(docs.iterdir()):
                if f.is_file() and not f.is_symlink() and f.suffix.lower() in DOC_TYPES:
                    z.write(f, base + "docs/" + f.name)
        z.writestr(base + "agent.yaml", yaml.safe_dump(agent, sort_keys=False, allow_unicode=True, width=110))
        z.writestr(base + "HOW_TO_RUN.txt", HOW_TO_RUN)
    return Response(buf.getvalue(), media_type="application/zip",
                    headers={"Content-Disposition": f'attachment; filename="forgeai-agent-{safe}.zip"'})


@app.get("/api/runs")
def runs(uid: str | None = Depends(_viewer)):
    out = []
    for name, d in run_dirs().items():
        if not visible(d, uid):
            continue
        c = _json(d / "certificate.json", {})
        h = c.get("headline", {})
        title = c.get("agent", name).strip()
        if len(title) >= 58 and " " in title:  # the agent name is cut at a fixed length: end it on a whole word
            title = title.rsplit(" ", 1)[0] + "..."
        out.append({"name": name, "label": name.replace("~", " / "), "title": title,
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
def run_detail(name: str, uid: str | None = Depends(_viewer)):
    d = _run(name, uid)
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


# on a public copy there is no local model, and a custom URL would let anyone make the server call any address
BLOCKED_WHEN_PUBLIC = ("local", "custom")


def _check_provider(provider: str) -> None:
    if auth.public() and provider in BLOCKED_WHEN_PUBLIC:
        raise HTTPException(400, "this option is only available when you run ForgeAI on your own computer")


@app.get("/api/status")
def status(uid: str | None = Depends(_viewer)):
    from ..gateway.choice import PROVIDERS

    saved = set(auth.load_keys(uid)) if uid else set()
    return {"local": _local_up(), "accounts": auth.config() is not None, "default_allowed": auth.share_env_keys(),
            "public": auth.public(), "providers": [
        {"id": k, "label": v["label"], "saved": k in saved,
         "has_key": k in saved or bool(auth.share_env_keys() and v["key_env"] and os.environ.get(v["key_env"]))}
        for k, v in PROVIDERS.items() if not (auth.public() and k in BLOCKED_WHEN_PUBLIC)]}


@app.get("/api/auth/config")
def auth_config():
    return {"config": auth.config()}


@app.get("/api/keys")
def keys(uid: str | None = Depends(auth.user)):
    return {"saved": sorted(auth.load_keys(uid)) if uid and auth.config() else []}


@app.post("/api/keys")
def set_key(body: dict, uid: str | None = Depends(auth.user)):
    from ..gateway.choice import PROVIDERS

    provider = str(body.get("provider", ""))
    if uid is None or auth.config() is None:
        raise HTTPException(400, "accounts are not set up: keys come from .env or the page")
    if provider not in PROVIDERS or provider == "local":
        raise HTTPException(400, "unknown provider")
    auth.save_key(uid, provider, str(body.get("key", ""))[:400])
    return {"saved": sorted(auth.load_keys(uid))}


@app.post("/api/models")
def models(body: dict, uid: str | None = Depends(auth.user)):
    from ..gateway.choice import list_models

    provider = str(body.get("provider", ""))
    _check_provider(provider)
    try:
        return {"models": list_models(provider, _key_for(uid, provider, str(body.get("key", ""))), str(body.get("base_url", "")))}
    except (ValueError, httpx.HTTPError) as e:
        raise HTTPException(400, scrub(str(e), str(body.get("key", "")))[:200])


def _key_for(uid: str | None, provider: str, typed: str) -> str:
    """A typed key wins, then the user's saved key; the machine's .env only when sharing is allowed."""
    from ..gateway.choice import PROVIDERS

    key = typed.strip() or (auth.load_keys(uid).get(provider, "") if uid else "")
    if not key and not auth.share_env_keys() and PROVIDERS.get(provider, {}).get("key_env"):
        raise HTTPException(400, "add your own API key for this provider (type it, or save it on the Account page)")
    return key


def _chosen(choice: dict | None, uid: str | None = None):
    """The gateway for the model the user picked on the page, or None to use models.yaml."""
    from ..gateway.choice import gateway_for

    if not choice or not choice.get("provider") or choice.get("provider") == "default":
        if not auth.share_env_keys():
            raise HTTPException(400, "choose a provider and add your API key")
        return None
    provider, model, grader, typed, base_url = (str(choice.get(k, "")) for k in ("provider", "model", "grader", "key", "base_url"))
    _check_provider(provider)
    try:
        return gateway_for(provider, model, grader, _key_for(uid, provider, typed), base_url)
    except ValueError as e:
        raise HTTPException(400, str(e))


# ------------------------------------------------------------------ chat
_RUNNERS: dict[str, object] = {}
_LOCK = threading.Lock()


def _runner(name: str, uid: str | None = None):
    with _LOCK:
        d = _run(name, uid)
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
def chat(body: dict, uid: str | None = Depends(auth.user)):
    question = str(body.get("message", "")).strip()[:1000]
    if not question:
        raise HTTPException(400, "empty question")
    history = [{"role": m["role"], "content": str(m["content"])[:2000]} for m in (body.get("history") or [])
               if m.get("role") in ("user", "assistant")][-6:]
    r = _runner(str(body.get("run", "")), uid)
    gw = _chosen(body.get("model"), uid)
    if gw is not None:
        from ..runtime.runner import Runner

        r = Runner(r.agent, r.corpus, gw)
    t0 = time.time()
    try:
        a = r.answer(question, history=history, stage="web_chat")
    except Exception as e:  # no model reachable, rate limit: say which, don't 500
        typed = str((body.get("model") or {}).get("key", ""))
        used = gw.keys.values() if gw is not None else ()
        raise HTTPException(503, f"no model could answer: {type(e).__name__}: {scrub(str(e), typed, *used)[:300]}")
    return {"status": a.status, "refusal_type": a.refusal_type, "answer": a.answer, "handoff": a.handoff,
            "claims": [c.model_dump() for c in a.claims],
            "tools": [{"name": t["name"], "args": t["args"], "output": json.dumps(t["output"], default=str)[:300]} for t in a.tool_trace],
            "guard": [v.model_dump() for v in a.violations], "dropped": [c.model_dump() for c in a.dropped_claims],
            "retrieved": a.retrieved, "model": a.model, "seconds": round(time.time() - t0, 1)}


# ------------------------------------------------------------------ build
_BUILDS: dict[str, dict] = {}


@app.post("/api/build")
def start_build(brief: str = Form(...), profile: str = Form("light"), choice: str = Form("{}"),
                files: list[UploadFile] = File(...), uid: str | None = Depends(auth.user)):
    if any(not s["done"] for s in _BUILDS.values()):
        raise HTTPException(409, "a build is already running")
    if profile not in ("light", "quick", "standard"):
        raise HTTPException(400, "unknown profile")
    if not brief.strip():
        raise HTTPException(400, "write a brief first")
    try:
        picked = json.loads(choice or "{}")
    except ValueError:
        raise HTTPException(400, "bad model choice")
    gw = _chosen(picked, uid)
    if (gw is None or picked.get("provider") == "local") and not _local_up():
        raise HTTPException(400, "the local model server is not running: pick a provider with a key, or start scripts/serve_local.sh")
    docs_in = [(Path(f.filename or "").name, f) for f in files]
    docs_in = [(n, f) for n, f in docs_in if Path(n).suffix.lower() in DOC_TYPES]
    if auth.public():
        if uid is None:
            raise HTTPException(400, "reload the page and try again")
        if len(docs_in) > 8 or len(brief) > 4000 or sum(f.size or 0 for _, f in docs_in) > 5_000_000:
            raise HTTPException(413, "the online demo takes up to 8 documents, 5 MB in total, and a short brief")
        if profile != "light":
            raise HTTPException(400, "the online demo builds the light profile only")
    if not docs_in:
        raise HTTPException(400, f"upload at least one document ({', '.join(sorted(DOC_TYPES))})")
    from ..gateway import llm

    name = f"web-{time.strftime('%Y%m%d-%H%M%S')}"
    out = RUNS / name
    docs = out / "docs"
    docs.mkdir(parents=True, exist_ok=True)
    for fname, f in docs_in:
        with open(docs / fname, "wb") as fh:
            shutil.copyfileobj(f.file, fh)
    (out / "brief_input.md").write_text(brief)
    if uid:
        (out / "owner").write_text(uid)
    state = _BUILDS[name] = {"done": False, "error": "", "owner": uid}

    def work():
        try:
            from ..build import build

            build(out / "brief_input.md", docs, out, unattended=True, profile="fleet" if profile == "light" else profile,
                  gw=gw or llm.Gateway())
        except Exception as e:  # shown in the log panel
            state["error"] = scrub(f"{type(e).__name__}: {e}", *(gw.keys.values() if gw is not None else ()))[:600]
        state["done"] = True

    threading.Thread(target=work, daemon=True).start()
    return {"id": name}


@app.get("/api/build/{name}")
def build_status(name: str, uid: str | None = Depends(auth.user)):
    state = _BUILDS.get(name)
    if not state or state.get("owner") != uid:
        raise HTTPException(404, "unknown build")
    log = RUNS / name / "build.log"
    return {"log": scrub(log.read_text()[-20000:]) if log.exists() else "starting...", "done": state["done"], "error": state["error"]}


@app.get("/{slug}", response_class=HTMLResponse)
def page(slug: str):
    if slug not in PAGES:
        raise HTTPException(404)
    return _layout(slug)


@app.api_route("/", methods=["GET", "HEAD"], response_class=HTMLResponse)
def home():
    return _layout("")


def main(port: int = 7860):
    import uvicorn

    host = "127.0.0.1"
    if auth.public():
        host, port = "0.0.0.0", int(os.environ.get("PORT", port))
    print(f"ForgeAI web app on {host}:{port}{' (public: visitors bring their own keys)' if auth.public() else ''}")
    uvicorn.run(app, host=host, port=port, log_level="warning")
