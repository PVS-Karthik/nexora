"""Optional GDELT public news integration with timeout, SQLite caching,
and honest unavailable fallback (never fabricates news headlines).
"""
from __future__ import annotations

import json
from typing import Any

import httpx

from ..db import get_conn, json_loads


def fetch_market_news(query: str = "consumer electronics retail India", max_records: int = 6) -> dict[str, Any]:
    clean_q = query.strip()[:120] or "consumer electronics"

    with get_conn() as conn:
        cached = conn.execute(
            "SELECT payload_json, fetched_at FROM news_cache WHERE query = ? AND fetched_at >= datetime('now', '-6 hours')",
            (clean_q.lower(),),
        ).fetchone()
        if cached:
            payload = json_loads(cached["payload_json"], {})
            return {**payload, "cached": True, "fetched_at": cached["fetched_at"]}

    try:
        url = "https://api.gdeltproject.org/api/v2/doc/doc"
        params = {
            "query": clean_q,
            "mode": "ArtList",
            "maxrecords": str(max_records),
            "format": "json",
            "sort": "DateDesc",
        }
        with httpx.Client(timeout=6.0) as client:
            res = client.get(url, params=params, headers={"User-Agent": "NEXORA-BI/1.0"})
            res.raise_for_status()
            data = res.json()

        articles = [
            {
                "title": a.get("title", ""),
                "url": a.get("url", ""),
                "source": a.get("domain", ""),
                "seen_date": a.get("seendate", ""),
            }
            for a in (data.get("articles") or [])[:max_records]
            if a.get("title") and a.get("url")
        ]
        payload = {"available": True, "source": "GDELT Public News API", "query": clean_q, "articles": articles}
        with get_conn() as conn:
            conn.execute(
                """
                INSERT INTO news_cache (query, payload_json, fetched_at) VALUES (?, ?, datetime('now'))
                ON CONFLICT(query) DO UPDATE SET payload_json = excluded.payload_json, fetched_at = datetime('now')
                """,
                (clean_q.lower(), json.dumps(payload)),
            )
        return {**payload, "cached": False}
    except Exception as exc:
        return {
            "available": False,
            "source": "GDELT Public News API",
            "query": clean_q,
            "articles": [],
            "reason": f"Live market news is temporarily unavailable ({type(exc).__name__}). No headlines are fabricated.",
        }
