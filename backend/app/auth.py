"""Authentication helpers: salted scrypt hashing + HS256 JWT + demo seeding."""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
import secrets
import time
from typing import Any

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from .config import DEMO_EMAIL, DEMO_NAME, DEMO_PASSWORD, JWT_SECRET, JWT_TTL_SECONDS
from .db import get_conn, row_to_dict

bearer_scheme = HTTPBearer(auto_error=False)


def _b64url_encode(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")


def _b64url_decode(val: str) -> bytes:
    pad = "=" * ((4 - len(val) % 4) % 4)
    return base64.urlsafe_b64decode(val + pad)


def hash_password(password: str) -> str:
    salt = secrets.token_hex(16)
    dk = hashlib.scrypt(password.encode("utf-8"), salt=salt.encode("utf-8"), n=2**14, r=8, p=1, dklen=64)
    return f"{salt}:{dk.hex()}"


def verify_password(password: str, stored: str) -> bool:
    if ":" not in stored:
        return False
    salt, expected_hex = stored.split(":", 1)
    dk = hashlib.scrypt(password.encode("utf-8"), salt=salt.encode("utf-8"), n=2**14, r=8, p=1, dklen=64)
    return hmac.compare_digest(dk.hex(), expected_hex)


def create_access_token(user: dict[str, Any]) -> str:
    now = int(time.time())
    header = _b64url_encode(json.dumps({"alg": "HS256", "typ": "JWT"}).encode("utf-8"))
    payload = _b64url_encode(
        json.dumps(
            {
                "sub": user["id"],
                "email": user["email"],
                "name": user["name"],
                "role": user["role"],
                "iat": now,
                "exp": now + JWT_TTL_SECONDS,
            }
        ).encode("utf-8")
    )
    sig = hmac.new(JWT_SECRET.encode("utf-8"), f"{header}.{payload}".encode("ascii"), hashlib.sha256).digest()
    return f"{header}.{payload}.{_b64url_encode(sig)}"


def decode_access_token(token: str) -> dict[str, Any] | None:
    try:
        parts = token.split(".")
        if len(parts) != 3:
            return None
        header, payload, sig = parts
        expected = _b64url_encode(
            hmac.new(JWT_SECRET.encode("utf-8"), f"{header}.{payload}".encode("ascii"), hashlib.sha256).digest()
        )
        if not hmac.compare_digest(sig, expected):
            return None
        data = json.loads(_b64url_decode(payload).decode("utf-8"))
        if data.get("exp", 0) < int(time.time()):
            return None
        return data
    except Exception:
        return None


def ensure_demo_user() -> dict[str, Any]:
    with get_conn() as conn:
        existing = conn.execute("SELECT id, name, email, role, created_at FROM users WHERE email = ?", (DEMO_EMAIL,)).fetchone()
        if existing:
            return row_to_dict(existing)  # type: ignore[return-value]
        cur = conn.execute(
            "INSERT INTO users (name, email, password_hash, role) VALUES (?, ?, ?, ?)",
            (DEMO_NAME, DEMO_EMAIL, hash_password(DEMO_PASSWORD), "demo"),
        )
        uid = int(cur.lastrowid)
        conn.execute("INSERT OR IGNORE INTO user_preferences (user_id) VALUES (?)", (uid,))
        row = conn.execute("SELECT id, name, email, role, created_at FROM users WHERE id = ?", (uid,)).fetchone()
        return row_to_dict(row)  # type: ignore[return-value]


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
) -> dict[str, Any]:
    if not credentials or not credentials.credentials:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Authentication required.")
    payload = decode_access_token(credentials.credentials)
    if not payload:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired session token.")
    with get_conn() as conn:
        row = conn.execute(
            "SELECT id, name, email, role, created_at FROM users WHERE id = ?",
            (int(payload["sub"]),),
        ).fetchone()
    if not row:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Account no longer exists.")
    return row_to_dict(row)  # type: ignore[return-value]
