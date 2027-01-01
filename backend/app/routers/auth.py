"""Authentication router: register, login, demo login, me, password recovery, preferences."""
from __future__ import annotations

import re

from fastapi import APIRouter, Depends, HTTPException, status

from ..auth import (
    create_access_token,
    ensure_demo_user,
    get_current_user,
    hash_password,
    verify_password,
)
from ..config import DEMO_EMAIL, USE_SUPABASE
from ..db import get_conn, row_to_dict
from ..schemas import LoginRequest, PasswordRecoverRequest, PreferencesUpdate, RegisterRequest

router = APIRouter(prefix="/api/auth", tags=["auth"])


def _valid_email(email: str) -> bool:
    return bool(re.match(r"^[^\s@]+@[^\s@]+\.[^\s@]{2,}$", email.strip()))


@router.post("/register", status_code=status.HTTP_201_CREATED)
def register(payload: RegisterRequest):
    email = payload.email.strip().lower()
    if not _valid_email(email):
        raise HTTPException(status_code=400, detail="Please enter a valid email address.")

    with get_conn() as conn:
        exists = conn.execute("SELECT id FROM users WHERE email = ?", (email,)).fetchone()
        if exists:
            raise HTTPException(status_code=409, detail="An account with this email already exists.")
        cur = conn.execute(
            "INSERT INTO users (name, email, password_hash, role) VALUES (?, ?, ?, 'analyst')",
            (payload.name.strip(), email, hash_password(payload.password)),
        )
        uid = int(cur.lastrowid)
        conn.execute("INSERT OR IGNORE INTO user_preferences (user_id) VALUES (?)", (uid,))
        user = row_to_dict(conn.execute("SELECT id, name, email, role, created_at FROM users WHERE id = ?", (uid,)).fetchone())

    return {"token": create_access_token(user), "user": user, "auth_mode": "supabase" if USE_SUPABASE else "local-demo"}


@router.post("/login")
def login(payload: LoginRequest):
    email = payload.email.strip().lower()
    with get_conn() as conn:
        row = conn.execute(
            "SELECT id, name, email, password_hash, role, created_at FROM users WHERE email = ?",
            (email,),
        ).fetchone()
    if not row or not verify_password(payload.password, row["password_hash"]):
        raise HTTPException(status_code=401, detail="Invalid email or password.")
    user = {k: row[k] for k in ("id", "name", "email", "role", "created_at")}
    return {"token": create_access_token(user), "user": user, "auth_mode": "supabase" if USE_SUPABASE else "local-demo"}


@router.post("/demo")
def demo_login():
    """Convenient clearly-labelled demo login (no admin credentials exposed)."""
    user = ensure_demo_user()
    return {
        "token": create_access_token(user),
        "user": user,
        "auth_mode": "local-demo",
        "notice": f"Signed into isolated demonstration account ({DEMO_EMAIL}). Fictional sample data only.",
    }


@router.post("/recover")
def recover_password(payload: PasswordRecoverRequest):
    email = payload.email.strip().lower()
    if not _valid_email(email):
        raise HTTPException(status_code=400, detail="Enter a valid email address.")
    if USE_SUPABASE:
        return {"message": "If an account exists for this email, Supabase password recovery instructions have been requested."}
    return {
        "message": "Local demo mode does not send outbound email. In production, configure SUPABASE_URL and SUPABASE_ANON_KEY to enable Supabase password recovery."
    }


@router.get("/me")
def me(user: dict = Depends(get_current_user)):
    with get_conn() as conn:
        prefs = row_to_dict(conn.execute("SELECT default_currency, forecast_horizon_months, news_enabled FROM user_preferences WHERE user_id = ?", (user["id"],)).fetchone())
    return {
        "user": user,
        "preferences": prefs or {"default_currency": "INR", "forecast_horizon_months": 3, "news_enabled": 1},
        "auth_mode": "supabase" if USE_SUPABASE else "local-demo",
    }


@router.put("/preferences")
def update_preferences(payload: PreferencesUpdate, user: dict = Depends(get_current_user)):
    with get_conn() as conn:
        conn.execute(
            """
            INSERT INTO user_preferences (user_id, default_currency, forecast_horizon_months, news_enabled, updated_at)
            VALUES (?, ?, ?, ?, datetime('now'))
            ON CONFLICT(user_id) DO UPDATE SET
                default_currency = excluded.default_currency,
                forecast_horizon_months = excluded.forecast_horizon_months,
                news_enabled = excluded.news_enabled,
                updated_at = datetime('now')
            """,
            (user["id"], payload.default_currency, payload.forecast_horizon_months, 1 if payload.news_enabled else 0),
        )
    return {"updated": True, "preferences": payload.model_dump()}
