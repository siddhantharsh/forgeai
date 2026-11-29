"""One gateway for every model call.

- OpenAI-compatible HTTP for all providers (Groq, Cerebras, OpenRouter, Google AI Studio, Mistral, Ollama)
- role -> ordered candidates, automatic fallback on rate limits / outages / unknown models
- per-provider pacing (requests per minute)
- JSON output validated against a Pydantic model, one repair retry with the validator error
- on-disk cache so re-runs and demos cost zero tokens
- per-stage metering (calls, tokens, latency, cache hits, retries, format failures, fallbacks)
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import sqlite3
import threading
import time
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Iterable, TypeVar

import httpx
import yaml
from dotenv import load_dotenv
from pydantic import BaseModel, ValidationError

T = TypeVar("T", bound=BaseModel)

ROOT = Path(__file__).resolve().parents[2]
load_dotenv(ROOT / ".env")
os.environ.setdefault("OLLAMA_HOST", "http://localhost:11434")


class GatewayError(RuntimeError):
    pass


@dataclass
class Candidate:
    provider: str
    model: str
    extra: dict = field(default_factory=dict)

    @property
    def id(self) -> str:
        return f"{self.provider}:{self.model}"

    @classmethod
    def parse(cls, spec: str) -> "Candidate":
        main, _, params = spec.partition("|")
        provider, model = main.split(":", 1)
        extra = {}
        for kv in filter(None, params.split(",")):
            k, _, v = kv.partition("=")
            extra[k.strip()] = int(v) if v.isdigit() else v.strip()
        return cls(provider, model, extra)


@dataclass
class LLMResult:
    text: str
    parsed: Any = None
    candidate: str = ""
    prompt_tokens: int = 0
    completion_tokens: int = 0
    latency_s: float = 0.0
    cached: bool = False
    logprobs: list | None = None


@dataclass
class StageMeter:
    calls: int = 0
    cache_hits: int = 0
    prompt_tokens: int = 0
    completion_tokens: int = 0
    latency_s: float = 0.0
    retries: int = 0
    format_failures: int = 0
    fallbacks: int = 0
    by_model: dict = field(default_factory=lambda: defaultdict(int))


class _Pacer:
    """Minimum spacing between requests to one provider."""

    def __init__(self, rpm: float):
        self.interval = 60.0 / max(rpm, 1)
        self.lock = threading.Lock()
        self.next_at = 0.0

    def wait(self):
        with self.lock:
            now = time.monotonic()
            delay = self.next_at - now
            self.next_at = max(now, self.next_at) + self.interval
        if delay > 0:
            time.sleep(delay)


def _expand(s: str) -> str:
    return re.sub(r"\$\{(\w+)\}", lambda m: os.environ.get(m.group(1), ""), s)


def strip_thoughts(t: str) -> str:
    t = re.sub(r"<(think|thought|thinking|reasoning)>.*?</\1>", "", t, flags=re.S | re.I)
    t = re.sub(r"^\s*<(think|thought|thinking)>.*", "", t, flags=re.S | re.I) if re.match(r"^\s*<(think|thought|thinking)>", t, re.I) and not re.search(r"</(think|thought|thinking)>", t, re.I) else t
    return t.strip()


def _extract_json(text: str) -> Any:
    t = text.strip()
    t = strip_thoughts(t)
    fence = re.search(r"```(?:json)?\s*(.*?)```", t, flags=re.S)
    if fence:
        t = fence.group(1).strip()
    try:
        return json.loads(t)
    except json.JSONDecodeError:
        pass
    # first balanced {...} or [...]
    for open_c, close_c in (("{", "}"), ("[", "]")):
        start = t.find(open_c)
        while start != -1:
            depth, in_str, esc = 0, False, False
            for i in range(start, len(t)):
                ch = t[i]
                if in_str:
                    if esc:
                        esc = False
                    elif ch == "\\":
                        esc = True
                    elif ch == '"':
                        in_str = False
                    continue
                if ch == '"':
                    in_str = True
                elif ch == open_c:
                    depth += 1
                elif ch == close_c:
                    depth -= 1
                    if depth == 0:
                        try:
                            return json.loads(t[start : i + 1])
                        except json.JSONDecodeError:
                            break
            start = t.find(open_c, start + 1)
    raise ValueError("no JSON object found in model output")


LOCAL = ("local", "ollama")  # servers on this machine: no quota, never swap models because of one bad call


def _grammar_schema(model: type[BaseModel]) -> dict:
    """JSON schema for grammar-constrained decoding: every property required, so a small model can't skip fields."""
    schema = model.model_json_schema()

    def walk(node):
        if isinstance(node, dict):
            if isinstance(node.get("properties"), dict):
                node["required"] = list(node["properties"])
            for v in node.values():
                walk(v)
        elif isinstance(node, list):
            for v in node:
                walk(v)

    walk(schema)
    return schema


def _schema_hint(model: type[BaseModel]) -> str:
    schema = model.model_json_schema()
    return (
        "Respond with ONLY a JSON object (no prose, no code fences) that validates against this JSON Schema:\n"
        + json.dumps(schema, separators=(",", ":"))
    )


class Gateway:
    def __init__(self, config_path: Path | None = None, cache_path: Path | None = None, offline: bool = False,
                 config: dict | None = None, keys: dict | None = None):
        cfg = config or yaml.safe_load((config_path or Path(__file__).resolve().parents[1] / "models.yaml").read_text())
        self.keys = keys or {}  # keys a user typed for this gateway only: held in memory, never written anywhere
        self.providers: dict[str, dict] = cfg["providers"]
        self.roles: dict[str, list[Candidate]] = {
            role: [Candidate.parse(c) for c in cands] for role, cands in cfg["roles"].items()
        }
        self.offline = offline  # True -> only cache hits are allowed (replay mode)
        self.pacers = {p: _Pacer(v.get("rpm", 30)) for p, v in self.providers.items()}
        self.cooldown_until: dict[str, float] = defaultdict(float)
        self.dead: set[str] = set()
        self.meters: dict[str, StageMeter] = defaultdict(StageMeter)
        self.lock = threading.Lock()
        self.client = httpx.Client(timeout=httpx.Timeout(90.0, connect=10.0))
        cache_path = cache_path or ROOT / ".cache" / "llm.sqlite"
        cache_path.parent.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(cache_path, check_same_thread=False)
        self.db.execute("CREATE TABLE IF NOT EXISTS c (k TEXT PRIMARY KEY, v TEXT)")
        self.db_lock = threading.Lock()

    # ---------------- availability ----------------
    def _key(self, provider: str) -> str | None:
        if self.keys.get(provider):
            return self.keys[provider]
        env = self.providers[provider].get("key_env")
        return os.environ.get(env) if env else "ollama"

    def available(self, cand: Candidate) -> bool:
        if cand.id in self.dead:
            return False
        if not self._key(cand.provider):
            return False
        return time.monotonic() >= self.cooldown_until[cand.id]

    def candidates(self, role: str) -> list[Candidate]:
        if role not in self.roles:
            raise GatewayError(f"unknown role {role!r}")
        return self.roles[role]

    def role_family(self, role: str) -> str:
        """First reachable model id for a role (used to verify judge != agent family)."""
        for c in self.candidates(role):
            if self.available(c):
                return c.model
        return "none"

    # ---------------- cache ----------------
    def _cache_get(self, k: str) -> dict | None:
        with self.db_lock:
            row = self.db.execute("SELECT v FROM c WHERE k=?", (k,)).fetchone()
        return json.loads(row[0]) if row else None

    def _cache_put(self, k: str, v: dict):
        with self.db_lock:
            self.db.execute("INSERT OR REPLACE INTO c VALUES (?,?)", (k, json.dumps(v)))
            self.db.commit()

    # ---------------- raw call ----------------
    def _post(self, cand: Candidate, body: dict) -> dict:
        prov = self.providers[cand.provider]
        url = _expand(prov["base_url"]).rstrip("/") + "/chat/completions"
        headers = {"Content-Type": "application/json"}
        key = self._key(cand.provider)
        if key and prov.get("key_env"):
            headers["Authorization"] = f"Bearer {key}"
        if cand.provider == "openrouter":
            headers["X-Title"] = "ForgeAI"
        self.pacers[cand.provider].wait()
        timeout = httpx.Timeout(float(prov.get("timeout", 90)), connect=10.0)
        payload = {**body, **cand.extra, "model": cand.model}
        if prov.get("min_max_tokens"):  # models that "think" first need room before the visible answer
            payload["max_tokens"] = max(int(payload.get("max_tokens", 0)), int(prov["min_max_tokens"]))
        for key in prov.get("unsupported", []):  # parameters this API rejects outright (a 400 would drop the model)
            payload.pop(key, None)
        r = self.client.post(url, headers=headers, json=payload, timeout=timeout)
        if r.status_code == 429:
            ra = r.headers.get("retry-after")
            raise _RateLimited(float(ra) if ra and ra.replace(".", "").isdigit() else 20.0, r.text[:300])
        if r.status_code >= 500:
            raise _Transient(f"{r.status_code}: {r.text[:300]}")
        if r.status_code >= 400:
            raise _Rejected(f"{r.status_code}: {r.text[:400]}")
        return r.json()

    # ---------------- public API ----------------
    def chat(
        self,
        role: str,
        messages: list[dict],
        *,
        schema: type[T] | None = None,
        stage: str = "misc",
        temperature: float = 0.0,
        max_tokens: int = 1200,
        seed: int = 7,
        logprobs: bool = False,
        cache: bool = True,
        tag: str = "",
    ) -> LLMResult:
        if os.environ.get("FORGE_PUBLIC") == "1":
            cache = False  # a shared server must never hand one visitor an answer produced for another
        msgs = [dict(m) for m in messages]
        if schema is not None:
            hint = getattr(schema, "__prompt_hint__", None) or _schema_hint(schema)
            if msgs and msgs[0]["role"] == "system":
                msgs[0]["content"] = msgs[0]["content"] + "\n\n" + hint
            else:
                msgs.insert(0, {"role": "system", "content": hint})
        key_material = json.dumps(
            [role, self.candidates(role)[0].id, msgs, schema.__name__ if schema else None, temperature, max_tokens, seed,
             logprobs, tag],
            sort_keys=True,
        )
        k = hashlib.sha256(key_material.encode()).hexdigest()
        meter = self.meters[stage]
        if cache:
            hit = self._cache_get(k)
            if hit is not None:
                with self.lock:
                    meter.calls += 1
                    meter.cache_hits += 1
                res = LLMResult(**hit)
                res.cached = True
                if schema is not None:
                    res.parsed = schema.model_validate(hit["parsed"])
                return res
        if self.offline:
            raise GatewayError(f"offline/replay mode: no cached answer for stage={stage}")

        body: dict[str, Any] = {
            "messages": msgs,
            "temperature": temperature,
            "max_tokens": max_tokens,
        }
        if seed is not None:
            body["seed"] = seed
        if logprobs:
            body["logprobs"] = True
            body["top_logprobs"] = 5

        res = self._call_with_fallback(role, body, schema, meter, stage)
        if cache:
            dump = res.__dict__.copy()
            dump["parsed"] = res.parsed.model_dump() if isinstance(res.parsed, BaseModel) else res.parsed
            dump.pop("cached", None)
            self._cache_put(k, dump)
        return res

    def _call_with_fallback(self, role, body, schema, meter: StageMeter, stage: str) -> LLMResult:
        errors: list[str] = []
        tried = 0
        for cand in self.candidates(role):
            if not self.available(cand):
                continue
            if tried:
                with self.lock:
                    meter.fallbacks += 1
            tried += 1
            for attempt in range(3):
                t0 = time.monotonic()
                try:
                    use_body = dict(body)
                    if schema is not None and self.providers[cand.provider].get("constrain_json"):
                        use_body["response_format"] = {"type": "json_schema", "json_schema": {
                            "name": schema.__name__, "schema": _grammar_schema(schema)}}
                    data = self._post(cand, use_body)
                    text = strip_thoughts(data["choices"][0]["message"].get("content") or "")
                    usage = data.get("usage") or {}
                    lp = (data["choices"][0].get("logprobs") or {}).get("content")
                    res = LLMResult(
                        text=text,
                        candidate=cand.id,
                        prompt_tokens=int(usage.get("prompt_tokens") or 0),
                        completion_tokens=int(usage.get("completion_tokens") or 0),
                        latency_s=round(time.monotonic() - t0, 3),
                        logprobs=lp,
                    )
                    with self.lock:
                        meter.calls += 1
                        meter.prompt_tokens += res.prompt_tokens
                        meter.completion_tokens += res.completion_tokens
                        meter.latency_s += res.latency_s
                        meter.by_model[cand.id] += 1
                    if schema is None:
                        return res
                    try:
                        res.parsed = schema.model_validate(_extract_json(text))
                        return res
                    except (ValueError, ValidationError) as e:
                        with self.lock:
                            meter.format_failures += 1
                            meter.retries += 1
                        # one repair turn with the validator error
                        repair = dict(use_body)
                        repair["messages"] = body["messages"] + [
                            {"role": "assistant", "content": text[:4000]},
                            {
                                "role": "user",
                                "content": f"That output was invalid: {str(e)[:600]}\nReturn ONLY the corrected JSON object.",
                            },
                        ]
                        data = self._post(cand, repair)
                        text2 = (data["choices"][0]["message"].get("content") or "").strip()
                        usage = data.get("usage") or {}
                        with self.lock:
                            meter.calls += 1
                            meter.prompt_tokens += int(usage.get("prompt_tokens") or 0)
                            meter.completion_tokens += int(usage.get("completion_tokens") or 0)
                        try:
                            res.text = text2
                            res.parsed = schema.model_validate(_extract_json(text2))
                            return res
                        except (ValueError, ValidationError) as e2:
                            with self.lock:
                                meter.format_failures += 1
                            errors.append(f"{cand.id}: format {str(e2)[:200]}")
                            break  # next candidate
                except _RateLimited as e:
                    if e.retry_after <= 45 and attempt < 2:
                        with self.lock:
                            meter.retries += 1
                        time.sleep(e.retry_after + 0.5)
                        continue
                    self.cooldown_until[cand.id] = time.monotonic() + min(e.retry_after, 300)
                    errors.append(f"{cand.id}: rate limited ({e.retry_after:.0f}s)")
                    break
                except _Transient as e:
                    with self.lock:
                        meter.retries += 1
                    errors.append(f"{cand.id}: {e}")
                    if attempt == 2 and cand.provider not in LOCAL:  # overloaded: skip this provider for a while
                        self.cooldown_until[cand.id] = time.monotonic() + 120
                    time.sleep(2 * (attempt + 1))
                    continue
                except _Rejected as e:
                    if cand.provider in LOCAL:  # e.g. one oversized prompt: fail this call over, keep the model
                        errors.append(f"{cand.id}: rejected {e}")
                        break
                    self.dead.add(cand.id)
                    if "402" in str(e)[:5] or "credit" in str(e).lower() or "billing" in str(e).lower():
                        # provider out of credits / not subscribed: every paid model there is unusable for this run
                        for role_cands in self.roles.values():
                            for c2 in role_cands:
                                if c2.provider == cand.provider and not c2.model.endswith(":free"):
                                    self.dead.add(c2.id)
                    errors.append(f"{cand.id}: rejected {e}")
                    break
                except (httpx.TimeoutException, httpx.TransportError) as e:
                    with self.lock:
                        meter.retries += 1
                    errors.append(f"{cand.id}: transport {type(e).__name__}")
                    if cand.provider in LOCAL and isinstance(e, httpx.ConnectError):  # server not running
                        self.dead.add(cand.id)
                        break
                    continue
        # every candidate exhausted: if all are cooling down, wait for the soonest and retry once
        waits = [self.cooldown_until[c.id] - time.monotonic() for c in self.candidates(role)
                 if c.id not in self.dead and self._key(c.provider)]
        waits = [w for w in waits if w > 0]
        if waits and min(waits) < 120 and not getattr(self, "_in_wait", False):
            self._in_wait = True
            try:
                time.sleep(min(waits) + 1)
                return self._call_with_fallback(role, body, schema, meter, stage)
            finally:
                self._in_wait = False
        raise GatewayError(f"all candidates failed for role={role} stage={stage}: " + " | ".join(errors[-6:]))

    def json(self, role: str, system: str, user: str, schema: type[T], **kw) -> T:
        res = self.chat(role, [{"role": "system", "content": system}, {"role": "user", "content": user}], schema=schema, **kw)
        return res.parsed

    def text(self, role: str, system: str, user: str, **kw) -> str:
        return self.chat(role, [{"role": "system", "content": system}, {"role": "user", "content": user}], **kw).text

    def map(self, fn: Callable[[Any], Any], items: Iterable[Any], workers: int = 4) -> list[Any]:
        items = list(items)
        if workers <= 1 or len(items) <= 1:
            return [fn(x) for x in items]
        with ThreadPoolExecutor(max_workers=workers) as ex:
            return list(ex.map(fn, items))

    def meter_report(self) -> dict:
        out = {}
        for stage, m in self.meters.items():
            out[stage] = {
                "calls": m.calls,
                "cache_hits": m.cache_hits,
                "prompt_tokens": m.prompt_tokens,
                "completion_tokens": m.completion_tokens,
                "latency_s": round(m.latency_s, 1),
                "retries": m.retries,
                "format_failures": m.format_failures,
                "fallbacks": m.fallbacks,
                "by_model": dict(m.by_model),
            }
        return out

    def total_tokens(self) -> int:
        return sum(m.prompt_tokens + m.completion_tokens for m in self.meters.values())


class _RateLimited(Exception):
    def __init__(self, retry_after: float, msg: str = ""):
        super().__init__(msg)
        self.retry_after = retry_after


class _Transient(Exception):
    pass


class _Rejected(Exception):
    pass


_GW: Gateway | None = None


def gateway() -> Gateway:
    global _GW
    if _GW is None:
        _GW = Gateway()
    return _GW


def set_gateway(gw: Gateway):
    global _GW
    _GW = gw
