"""Accounts for the web app: Firebase says who the user is; the server encrypts their model keys.

- Off unless FIREBASE_API_KEY and FIREBASE_PROJECT_ID are set (a single person on their own laptop needs no login).
- The browser signs in with Firebase and sends the ID token; the server verifies its signature, audience, issuer and
  expiry against Google's public certificates (no service-account secret needed).
- Saved model keys are encrypted by this server and never sent back to the browser. On a host with FORGE_VAULT_SECRET
  set, only the ciphertext is stored, in the user's own Firestore record (read and written with the user's own token,
  so the security rules in firestore.rules apply; no service-account secret is needed). Without it, the ciphertext
  stays in a file on this machine.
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
from cryptography.fernet import Fernet, InvalidToken
from cryptography.x509 import load_pem_x509_certificate
from fastapi import HTTPException, Request

from ..gateway import llm  # noqa: F401  (loads .env)

DATA = Path(__file__).resolve().parents[2] / ".data"
CERTS_URL = "https://www.googleapis.com/robot/v1/metadata/x509/securetoken@system.gserviceaccount.com"
_certs: dict = {"until": 0.0, "keys": {}}
_lock = threading.Lock()
_lock_vault = threading.Lock()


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


class UserId(str):
    """The signed-in user's id, carrying the ID token the vault needs to reach that user's own record."""
    token: str = ""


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
        uid = UserId(verify(header[7:], c["projectId"])["sub"])
    except ValueError:
        raise HTTPException(401, "your sign-in has expired or is not valid: sign in again")
    uid.token = header[7:]
    return uid


# ------------------------------------------------------------------ the key vault
def _local_secret() -> bytes:
    DATA.mkdir(mode=0o700, exist_ok=True)
    f = DATA / "secret.key"
    if not f.exists():
        fd = os.open(f, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        os.write(fd, Fernet.generate_key())
        os.close(fd)
    return f.read_bytes()


def _fernet() -> Fernet:
    return Fernet(os.environ.get("FORGE_VAULT_SECRET", "").strip().encode() or _local_secret())


def _cloud() -> str | None:
    """The Firebase project whose Firestore keeps the vault, when the server has its own encryption secret."""
    c = config()
    return c["projectId"] if c and os.environ.get("FORGE_VAULT_SECRET", "").strip() else None


def _vault(uid: str) -> Path:
    return DATA / f"keys-{hashlib.sha256(uid.encode()).hexdigest()[:32]}.bin"


def _record(project: str, uid: str) -> str:
    return f"https://firestore.googleapis.com/v1/projects/{project}/databases/(default)/documents/vaults/{uid}"


def _read_blob(uid: str) -> bytes | None:
    project = _cloud()
    if not project:
        f = _vault(uid)
        return f.read_bytes() if f.exists() else None
    token = getattr(uid, "token", "")
    if not token:
        return None
    try:
        r = httpx.get(_record(project, uid), headers={"Authorization": f"Bearer {token}"}, timeout=15)
    except httpx.HTTPError:
        raise HTTPException(503, "the key store could not be reached, try again")
    if r.status_code == 404:
        return None
    if r.status_code != 200:
        raise HTTPException(503, f"the key store refused the request ({r.status_code})")
    return r.json().get("fields", {}).get("blob", {}).get("stringValue", "").encode() or None


def _write_blob(uid: str, blob: bytes) -> None:
    project = _cloud()
    if not project:
        DATA.mkdir(mode=0o700, exist_ok=True)
        fd = os.open(_vault(uid), os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        os.write(fd, blob)
        os.close(fd)
        return
    token = getattr(uid, "token", "")
    if not token:
        raise HTTPException(401, "sign in again to save keys")
    try:
        r = httpx.patch(_record(project, uid), headers={"Authorization": f"Bearer {token}"},
                        json={"fields": {"blob": {"stringValue": blob.decode()}}}, timeout=15)
    except httpx.HTTPError:
        raise HTTPException(503, "the key store could not be reached, try again")
    if r.status_code != 200:
        raise HTTPException(503, f"the key store refused the request ({r.status_code})")


def load_keys(uid: str) -> dict[str, str]:
    blob = _read_blob(uid)
    if not blob:
        return {}
    try:
        data = json.loads(_fernet().decrypt(blob))
    except (InvalidToken, ValueError):
        return {}  # written under another secret, or tampered with: treat as nothing saved
    if data.get("uid") != str(uid):  # a record copied from someone else is worthless
        return {}
    return data.get("keys", {})


def save_key(uid: str, provider: str, key: str) -> None:
    """Store (or, with an empty key, forget) one provider's key for this user."""
    with _lock_vault:
        keys = load_keys(uid)
        if key.strip():
            keys[provider] = key.strip()
        else:
            keys.pop(provider, None)
        _write_blob(uid, _fernet().encrypt(json.dumps({"uid": str(uid), "keys": keys}).encode()))
