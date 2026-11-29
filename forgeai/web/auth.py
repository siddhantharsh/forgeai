"""Accounts for the web app: Firebase says who the user is; this machine keeps their model keys, encrypted.

- Off unless FIREBASE_API_KEY and FIREBASE_PROJECT_ID are set (a single person on their own laptop needs no login).
- The browser signs in with Firebase and sends the ID token; the server verifies its signature, audience, issuer and
  expiry against Google's public certificates (no service-account secret needed).
- Saved model keys are encrypted with a key that never leaves this machine and are never sent back to the browser.
  They are not stored in Firebase.
"""
from __future__ import annotations

import hashlib
import json
import os
import threading
import time
from pathlib import Path

import httpx
import jwt
from cryptography.fernet import Fernet
from cryptography.x509 import load_pem_x509_certificate
from fastapi import HTTPException, Request

from ..gateway import llm  # noqa: F401  (loads .env)

DATA = Path(__file__).resolve().parents[2] / ".data"
CERTS_URL = "https://www.googleapis.com/robot/v1/metadata/x509/securetoken@system.gserviceaccount.com"
_certs: dict = {"until": 0.0, "keys": {}}
_lock = threading.Lock()


def config() -> dict | None:
    """The public Firebase web config, or None when accounts are off."""
    c = {"apiKey": os.environ.get("FIREBASE_API_KEY", "").strip(), "authDomain": os.environ.get("FIREBASE_AUTH_DOMAIN", "").strip(),
         "projectId": os.environ.get("FIREBASE_PROJECT_ID", "").strip(), "appId": os.environ.get("FIREBASE_APP_ID", "").strip()}
    if not c["apiKey"] or not c["projectId"]:
        return None
    c["authDomain"] = c["authDomain"] or f"{c['projectId']}.firebaseapp.com"
    return c


def public() -> bool:
    """A hosted copy that strangers can open: visitors bring their own keys and see only their own builds."""
    return os.environ.get("FORGE_PUBLIC") == "1"


def share_env_keys() -> bool:
    """May users spend the keys in this machine's environment? Never on a public copy; off once accounts are on."""
    if public():
        return False
    return config() is None or os.environ.get("FORGE_SHARE_ENV_KEYS") == "1"


def _public_key(kid: str):
    with _lock:
        if time.time() > _certs["until"]:
            r = httpx.get(CERTS_URL, timeout=10)
            r.raise_for_status()
            _certs["keys"] = {k: load_pem_x509_certificate(v.encode()).public_key() for k, v in r.json().items()}
            _certs["until"] = time.time() + 3600
        return _certs["keys"].get(kid)


def verify(token: str, project: str, key_for=_public_key) -> dict:
    """Claims of a valid Firebase ID token; raises ValueError otherwise."""
    try:
        head = jwt.get_unverified_header(token)
        key = key_for(head.get("kid", ""))
        if head.get("alg") != "RS256" or key is None:
            raise ValueError("unknown signing key")
        claims = jwt.decode(token, key, algorithms=["RS256"], audience=project,
                            issuer=f"https://securetoken.google.com/{project}", options={"require": ["exp", "iat", "sub"]})
    except (jwt.PyJWTError, httpx.HTTPError) as e:
        raise ValueError(str(e))
    if not claims.get("sub"):
        raise ValueError("no user in token")
    return claims


def user(request: Request) -> str | None:
    """The signed-in user's id; None when accounts are off; 401 when they are on and the caller is not signed in."""
    c = config()
    if c is None:
        if public():  # no accounts: a random id the visitor's browser keeps tells their builds apart
            visitor = request.headers.get("x-visitor", "")
            return f"visitor:{visitor}" if len(visitor) >= 24 and visitor.isalnum() else None
        return None
    header = request.headers.get("authorization", "")
    if not header.startswith("Bearer "):
        raise HTTPException(401, "sign in first (Account page)")
    try:
        return verify(header[7:], c["projectId"])["sub"]
    except ValueError:
        raise HTTPException(401, "your sign-in has expired or is not valid: sign in again")


# ------------------------------------------------------------------ the key vault
def _fernet() -> Fernet:
    DATA.mkdir(mode=0o700, exist_ok=True)
    f = DATA / "secret.key"
    if not f.exists():
        fd = os.open(f, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        os.write(fd, Fernet.generate_key())
        os.close(fd)
    return Fernet(f.read_bytes())


def _vault(uid: str) -> Path:
    return DATA / f"keys-{hashlib.sha256(uid.encode()).hexdigest()[:32]}.bin"


def load_keys(uid: str) -> dict[str, str]:
    f = _vault(uid)
    if not f.exists():
        return {}
    return json.loads(_fernet().decrypt(f.read_bytes()))


def save_key(uid: str, provider: str, key: str) -> None:
    """Store (or, with an empty key, forget) one provider's key for this user."""
    with _lock:
        keys = load_keys(uid)
        if key.strip():
            keys[provider] = key.strip()
        else:
            keys.pop(provider, None)
        blob = _fernet().encrypt(json.dumps(keys).encode())
        f = _vault(uid)
        fd = os.open(f, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        os.write(fd, blob)
        os.close(fd)
