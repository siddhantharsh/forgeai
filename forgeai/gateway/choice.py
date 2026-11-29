"""A gateway for models a user picks (provider, model names and their own key) instead of models.yaml."""
from __future__ import annotations

import os

import httpx

from .llm import Gateway

PROVIDERS: dict[str, dict] = {
    "local": {"label": "Local model (llama.cpp)", "base_url": "http://127.0.0.1:8080/v1", "key_env": None, "rpm": 6000,
              "timeout": 600, "constrain_json": True},
    "groq": {"label": "Groq", "base_url": "https://api.groq.com/openai/v1", "key_env": "GROQ_API_KEY", "rpm": 28},
    "cerebras": {"label": "Cerebras", "base_url": "https://api.cerebras.ai/v1", "key_env": "CEREBRAS_API_KEY", "rpm": 300},
    "openrouter": {"label": "OpenRouter", "base_url": "https://openrouter.ai/api/v1", "key_env": "OPENROUTER_API_KEY", "rpm": 60},
    "google": {"label": "Google AI Studio", "base_url": "https://generativelanguage.googleapis.com/v1beta/openai",
               "key_env": "GOOGLE_API_KEY", "rpm": 28, "unsupported": ["seed"], "min_max_tokens": 2000},
    "mistral": {"label": "Mistral", "base_url": "https://api.mistral.ai/v1", "key_env": "MISTRAL_API_KEY", "rpm": 50,
                "unsupported": ["seed"]},
    "custom": {"label": "Other OpenAI-compatible", "base_url": "", "key_env": "CUSTOM_API_KEY", "rpm": 30},
}
SKIP = ("whisper", "guard", "embed", "tts", "orpheus", "vision-only", "moderation", "rerank")


def _provider(name: str, base_url: str = "") -> dict:
    if name not in PROVIDERS:
        raise ValueError("unknown provider")
    cfg = dict(PROVIDERS[name])
    if name == "custom":
        if not base_url.startswith(("http://", "https://")):
            raise ValueError("give the base URL of the API, for example https://host/v1")
        cfg["base_url"] = base_url.rstrip("/")
    return cfg


def _key(name: str, cfg: dict, key: str) -> str:
    return key.strip() or (os.environ.get(cfg["key_env"], "") if cfg.get("key_env") else "local")


def list_models(name: str, key: str = "", base_url: str = "") -> list[str]:
    cfg = _provider(name, base_url)
    token = _key(name, cfg, key)
    if not token:
        raise ValueError("add an API key for this provider")
    r = httpx.get(cfg["base_url"] + "/models", headers={"Authorization": f"Bearer {token}"} if cfg.get("key_env") else {},
                  timeout=15)
    if r.status_code != 200:
        raise ValueError(f"the provider refused the request ({r.status_code}): check the key")
    ids = [str(m.get("id", "")).removeprefix("models/") for m in r.json().get("data", [])]
    return sorted(i for i in ids if i and not any(s in i.lower() for s in SKIP))


def _spec(provider: str, model: str) -> str:
    extra = ""
    if provider in ("groq", "cerebras") and "gpt-oss" in model:  # thinking eats the reply budget of short calls
        extra = "|reasoning_effort=low"
    elif provider in ("groq", "cerebras") and "qwen" in model:
        extra = "|reasoning_effort=none"
    return f"{provider}:{model}{extra}"


def gateway_for(name: str, model: str, grader: str = "", key: str = "", base_url: str = "") -> Gateway:
    """All stages use `model`; grading and fix proposals use `grader` (a different model is better)."""
    cfg = _provider(name, base_url)
    token = _key(name, cfg, key)
    if not token:
        raise ValueError("add an API key for this provider")
    if not model.strip():
        raise ValueError("choose a model")
    main, judge = _spec(name, model.strip()), _spec(name, (grader or model).strip())
    roles = {"agent": [main], "builder": [main], "planner": [main], "judge": [judge], "critic": [judge]}
    return Gateway(config={"providers": {name: cfg}, "roles": roles}, keys={name: token})
