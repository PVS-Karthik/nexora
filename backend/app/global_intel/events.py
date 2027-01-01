"""Real-time Event Bus (Server-Sent Events) + Deduplication + Alert Evaluator.

Supports genuine incoming events from SEC/GLEIF/GDELT refreshes AND strictly
labelled simulated demonstration events (is_simulated=1) never mixed with real data.
"""
from __future__ import annotations

import asyncio
import json
import secrets
from datetime import datetime, timezone
from typing import Any

from ..db import get_conn

_SUBSCRIBERS: set[asyncio.Queue[dict[str, Any]]] = set()
_LAST_EVENT_AT: str | None = None
_MAIN_LOOP: asyncio.AbstractEventLoop | None = None


def set_event_loop(loop: asyncio.AbstractEventLoop) -> None:
    global _MAIN_LOOP
    _MAIN_LOOP = loop


def get_last_event_at() -> str | None:
    return _LAST_EVENT_AT


def subscribe() -> asyncio.Queue[dict[str, Any]]:
    q: asyncio.Queue[dict[str, Any]] = asyncio.Queue(maxsize=100)
    _SUBSCRIBERS.add(q)
    return q


def unsubscribe(q: asyncio.Queue[dict[str, Any]]) -> None:
    _SUBSCRIBERS.discard(q)


def broadcast_event(event_type: str, payload: dict[str, Any]) -> None:
    global _LAST_EVENT_AT
    _LAST_EVENT_AT = datetime.now(timezone.utc).isoformat()
    msg = {"event": event_type, "data": payload, "server_ts": _LAST_EVENT_AT}
    for q in list(_SUBSCRIBERS):
        try:
            if _MAIN_LOOP and _MAIN_LOOP.is_running():
                _MAIN_LOOP.call_soon_threadsafe(lambda qq=q, mm=msg: qq.put_nowait(mm) if not qq.full() else None)
            elif not q.full():
                q.put_nowait(msg)
        except Exception:
            pass


def ingest_corporate_event(
    company_id: int,
    dedup_key: str,
    event_category: str,
    importance: str,
    title: str,
    description: str,
    source_provider: str,
    source_url: str | None = None,
    event_date: str | None = None,
    published_at: str | None = None,
    verification_status: str = "verified",
    is_simulated: bool = False,
) -> dict[str, Any] | None:
    """Idempotently stores an event, evaluates user alert rules, creates notifications, and broadcasts SSE."""
    importance_rank = {"Low": 1, "Medium": 2, "High": 3, "Critical": 4}
    now = datetime.now(timezone.utc).isoformat()

    with get_conn() as conn:
        already = conn.execute("SELECT id FROM event_processing_log WHERE dedup_key = ?", (dedup_key,)).fetchone()
        if already:
            return None

        conn.execute(
            "INSERT INTO event_processing_log (dedup_key, event_type, company_id, processed_at) VALUES (?, ?, ?, ?)",
            (dedup_key, event_category, company_id, now),
        )
        cur = conn.execute(
            """
            INSERT INTO corporate_events (
                company_id, dedup_key, event_category, importance, title, description,
                event_date, published_at, retrieved_at, source_provider, source_url,
                verification_status, is_simulated
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                company_id,
                dedup_key,
                event_category,
                importance if importance in importance_rank else "Medium",
                title[:220],
                description[:1000],
                event_date,
                published_at,
                now,
                source_provider,
                source_url,
                verification_status,
                1 if is_simulated else 0,
            ),
        )
        event_id = int(cur.lastrowid)
        comp = conn.execute("SELECT canonical_name, country_code, industry FROM companies WHERE id = ?", (company_id,)).fetchone()
        comp_name = comp["canonical_name"] if comp else f"Company #{company_id}"

        # Evaluate matching user watchlist alerts
        watched_users = conn.execute(
            "SELECT DISTINCT user_id FROM watchlist_items WHERE company_id = ?",
            (company_id,),
        ).fetchall()
        rules = conn.execute(
            """
            SELECT user_id, event_category, min_importance
            FROM alert_rules
            WHERE enabled = 1 AND (company_id = ? OR company_id IS NULL)
            """,
            (company_id,),
        ).fetchall()

        notified_users = set()
        for r in rules:
            cat_ok = r["event_category"] in ("ALL", event_category)
            imp_ok = importance_rank.get(importance, 2) >= importance_rank.get(r["min_importance"], 2)
            if cat_ok and imp_ok:
                notified_users.add(int(r["user_id"]))
        for wu in watched_users:
            if importance in ("Critical", "High"):
                notified_users.add(int(wu["user_id"]))

        for uid in notified_users:
            conn.execute(
                """
                INSERT INTO notifications (user_id, company_id, event_id, title, body, importance, is_simulated)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    uid,
                    company_id,
                    event_id,
                    f"{'[SIMULATED DEMO] ' if is_simulated else ''}{comp_name}: {title}",
                    description[:400],
                    importance,
                    1 if is_simulated else 0,
                ),
            )

    payload = {
        "id": event_id,
        "company_id": company_id,
        "company_name": comp_name,
        "country_code": comp["country_code"] if comp else None,
        "industry": comp["industry"] if comp else None,
        "event_category": event_category,
        "importance": importance,
        "title": title,
        "description": description,
        "event_date": event_date,
        "published_at": published_at,
        "retrieved_at": now,
        "source_provider": source_provider,
        "source_url": source_url,
        "verification_status": verification_status,
        "is_simulated": is_simulated,
        "notifications_created": len(notified_users),
    }
    broadcast_event("company_event", payload)
    return payload


def emit_simulated_demo_event(company_id: int | None = None) -> dict[str, Any]:
    """Emits a clearly labelled SIMULATED demonstration event (never mixed with real data)."""
    with get_conn() as conn:
        if company_id:
            row = conn.execute("SELECT id, canonical_name FROM companies WHERE id = ?", (company_id,)).fetchone()
        else:
            row = conn.execute("SELECT id, canonical_name FROM companies ORDER BY is_simulated DESC, id ASC LIMIT 1").fetchone()

        if not row:
            cur = conn.execute(
                """
                INSERT INTO companies (
                    canonical_name, legal_name, entity_type, country_code, country_name,
                    industry, headquarters, status, status_evidence, is_simulated
                ) VALUES ('Nexora Global Demo Corp', 'Nexora Global Demo Corp', 'public', 'IN', 'India', 'Consumer Electronics', 'Hyderabad, India', 'active', 'Simulated Demo Entity', 1)
                """
            )
            cid = int(cur.lastrowid)
            cname = "Nexora Global Demo Corp"
        else:
            cid = int(row["id"])
            cname = row["canonical_name"]

    samples = [
        ("Product Launch", "High", "Simulated Product Announcement: Next-gen Smart Edge line", "Demonstration-only event showing live SSE dashboard delivery, timeline persistence, and alert evaluation."),
        ("Leadership Change", "High", "Simulated Executive Update: New VP of Global Operations appointed", "Demonstration-only event verifying real-time watchlist notification delivery."),
        ("Partnership", "Medium", "Simulated Strategic Alliance: Regional supply chain expansion announced", "Demonstration-only event illustrating company profile updates without page refresh."),
        ("Regulatory", "Critical", "Simulated Compliance Filing: Updated regional safety disclosure submitted", "Demonstration-only high-priority event demonstrating alert rule triggers."),
    ]
    cat, imp, title, desc = secrets.choice(samples)
    now_iso = datetime.now(timezone.utc).isoformat()
    return ingest_corporate_event(
        company_id=cid,
        dedup_key=f"sim-{secrets.token_hex(8)}",
        event_category=cat,
        importance=imp,
        title=title,
        description=f"{desc} (Company: {cname})",
        source_provider="demo_simulator",
        source_url=None,
        event_date=now_iso[:10],
        published_at=now_iso,
        verification_status="simulated_demo",
        is_simulated=True,
    ) or {}
