"""FastAPI Router: NEXORA Global Real-Time Company Intelligence Expansion."""
from __future__ import annotations

import asyncio
import json
from datetime import datetime, timezone
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from ..auth import get_current_user
from ..db import get_conn
from ..global_intel.entity_resolution import resolve_or_create_company
from ..global_intel.events import (
    emit_simulated_demo_event,
    get_last_event_at,
    ingest_corporate_event,
    subscribe,
    unsubscribe,
)
from ..global_intel.intelligence import build_company_intelligence, compute_freshness_label
from ..global_intel.providers import (
    fetch_gdelt_company_news,
    fetch_sec_filings_and_facts,
    search_gleif,
    search_sec_edgar,
    search_wikidata,
    test_provider_connection,
)
from ..global_intel.seed_mncs import load_snapshot_if_empty, seed_global_mncs

router = APIRouter(prefix="/api/global", tags=["global-intelligence"])


class WatchlistCreate(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    description: str = Field(default="", max_length=300)


class WatchlistItemAdd(BaseModel):
    company_id: int


class AlertRuleCreate(BaseModel):
    company_id: int | None = None
    event_category: str = Field(default="ALL", max_length=50)
    min_importance: str = Field(default="High", max_length=20)
    price_threshold: float | None = None


class ProviderToggle(BaseModel):
    enabled: bool
    refresh_interval_sec: int | None = Field(default=None, ge=60, le=604800)


class CompareRequest(BaseModel):
    company_ids: list[int] = Field(min_length=2, max_length=4)


class DemoEmitRequest(BaseModel):
    company_id: int | None = None


# ---------------- 1. GLOBAL DISCOVERY & SEARCH ----------------
@router.get("/search")
def global_search(
    q: str = Query(..., min_length=2, max_length=120),
    country: str | None = None,
    entity_type: str | None = None,
    enrich_live: bool = True,
    _user: dict = Depends(get_current_user),
):
    """Searches live public registries (GLEIF, SEC EDGAR, Wikidata) + local index, resolving entities cleanly."""
    discovered_ids: list[int] = []
    providers_used: list[str] = []

    if enrich_live:
        sec_hits = search_sec_edgar(q, limit=5)
        if sec_hits:
            providers_used.append("sec_edgar")
            for h in sec_hits:
                discovered_ids.append(resolve_or_create_company(h, is_simulated=False))

        gleif_hits = search_gleif(q, country_code=country, limit=5)
        if gleif_hits:
            providers_used.append("gleif")
            for h in gleif_hits:
                discovered_ids.append(resolve_or_create_company(h, is_simulated=False))

        if len(discovered_ids) < 4:
            wiki_hits = search_wikidata(q, limit=3)
            if wiki_hits:
                providers_used.append("wikidata")
                for h in wiki_hits:
                    discovered_ids.append(resolve_or_create_company(h, is_simulated=False))

    # Query unified index (deduplicated)
    with get_conn() as conn:
        sql = "SELECT * FROM companies WHERE 1=1"
        params: list[Any] = []
        if discovered_ids:
            placeholders = ",".join("?" for _ in set(discovered_ids))
            sql += f" AND (id IN ({placeholders}) OR LOWER(canonical_name) LIKE ?)"
            params.extend(list(set(discovered_ids)))
            params.append(f"%{q.lower()}%")
        else:
            sql += " AND (LOWER(canonical_name) LIKE ? OR EXISTS (SELECT 1 FROM company_aliases a WHERE a.company_id = companies.id AND LOWER(a.alias_name) LIKE ?) OR EXISTS (SELECT 1 FROM company_identifiers i WHERE i.company_id = companies.id AND LOWER(i.id_value) LIKE ?))"
            like = f"%{q.lower()}%"
            params.extend([like, like, like])
        if country:
            sql += " AND UPPER(country_code) = ?"
            params.append(country.upper())
        if entity_type and entity_type != "all":
            sql += " AND entity_type = ?"
            params.append(entity_type)
        sql += " ORDER BY is_simulated ASC, id DESC LIMIT 25"
        rows = [dict(r) for r in conn.execute(sql, params).fetchall()]

        out = []
        for r in rows:
            idents = [dict(i) for i in conn.execute("SELECT id_type, id_value, source_provider FROM company_identifiers WHERE company_id = ?", (r["id"],)).fetchall()]
            out.append({**r, "identifiers": idents, "freshness": compute_freshness_label(r["updated_at"])})

    ql = q.strip().lower()

    def _rank_company(item: dict[str, Any]) -> tuple:
        name = (item.get("canonical_name") or "").lower()
        idents = item.get("identifiers") or []
        exact_ticker = any(i["id_type"] == "TICKER" and i["id_value"].lower() == ql for i in idents)
        exact_name = name == ql or name.startswith(ql + " ") or name.startswith(ql + ",")
        is_etf_or_trust = any(w in name for w in (" etf", "trust", "fund", "yield shares"))
        is_public = item.get("entity_type") == "public"
        return (
            0 if exact_ticker else 1,
            0 if (exact_name and not is_etf_or_trust) else 1,
            0 if is_public else 1,
            0 if not is_etf_or_trust else 1,
            len(name),
        )

    out.sort(key=_rank_company)

    return {
        "query": q,
        "providers_used": providers_used,
        "count": len(out),
        "coverage_note": "Results combine SEC EDGAR (US public), GLEIF (global LEI legal entities), and Wikidata. Not every private business worldwide is indexed.",
        "companies": out,
    }


@router.post("/seed-mncs")
def trigger_seed_mncs(_user: dict = Depends(get_current_user)):
    """Fetches real major global MNCs (US, India, Europe, Asia, Americas) from live SEC EDGAR & GLEIF APIs."""
    return seed_global_mncs(enrich_sec_facts=True, max_sec=None)


@router.get("/companies")
def list_companies(
    q: str | None = None,
    country: str | None = None,
    entity_type: str | None = None,
    include_simulated: bool = False,
    limit: int = Query(default=150, ge=1, le=250),
    _user: dict = Depends(get_current_user),
):
    load_snapshot_if_empty()
    with get_conn() as conn:
        sql = "SELECT * FROM companies WHERE 1=1"
        params: list[Any] = []
        if not include_simulated:
            sql += " AND is_simulated = 0"
        if q:
            sql += " AND LOWER(canonical_name) LIKE ?"
            params.append(f"%{q.lower()}%")
        if country:
            sql += " AND UPPER(country_code) = ?"
            params.append(country.upper())
        if entity_type and entity_type != "all":
            sql += " AND entity_type = ?"
            params.append(entity_type)
        sql += " ORDER BY is_simulated ASC, updated_at DESC, id DESC LIMIT ?"
        params.append(limit)
        rows = [dict(r) for r in conn.execute(sql, params).fetchall()]

        out = []
        for r in rows:
            idents = [dict(i) for i in conn.execute("SELECT id_type, id_value, source_provider FROM company_identifiers WHERE company_id = ?", (r["id"],)).fetchall()]
            rev_row = conn.execute(
                """
                SELECT metric_value, currency, reporting_period
                FROM financial_observations
                WHERE company_id = ? AND metric_name = 'Revenue'
                ORDER BY reporting_period DESC LIMIT 1
                """,
                (r["id"],),
            ).fetchone()
            fil_count = conn.execute("SELECT COUNT(*) AS c FROM filing_records WHERE company_id = ?", (r["id"],)).fetchone()["c"]
            out.append({
                **r,
                "identifiers": idents,
                "freshness": compute_freshness_label(r["updated_at"]),
                "latest_revenue": float(rev_row["metric_value"]) if rev_row else None,
                "latest_revenue_currency": rev_row["currency"] if rev_row else None,
                "latest_revenue_period": rev_row["reporting_period"] if rev_row else None,
                "filings_count": int(fil_count),
            })

    # Rank real major public MNCs with reported financials first
    out.sort(key=lambda c: (
        1 if c.get("is_simulated") else 0,
        0 if c.get("latest_revenue") else 1,
        -(c.get("latest_revenue") or 0),
        0 if c.get("entity_type") == "public" else 1,
        c.get("canonical_name") or "",
    ))
    return {"companies": out}


# ---------------- 2. COMPANY PROFILE & ON-DEMAND REFRESH ----------------
@router.get("/companies/{company_id}")
def get_company_profile(company_id: int, _user: dict = Depends(get_current_user)):
    load_snapshot_if_empty()
    with get_conn() as conn:
        comp_row = conn.execute("SELECT * FROM companies WHERE id = ?", (company_id,)).fetchone()
        if not comp_row:
            raise HTTPException(status_code=404, detail="Company not found.")
        comp = dict(comp_row)
        identifiers = [dict(r) for r in conn.execute("SELECT * FROM company_identifiers WHERE company_id = ?", (company_id,)).fetchall()]
        aliases = [dict(r) for r in conn.execute("SELECT * FROM company_aliases WHERE company_id = ?", (company_id,)).fetchall()]
        relationships = [dict(r) for r in conn.execute("SELECT * FROM company_relationships WHERE company_id = ?", (company_id,)).fetchall()]
        provenance = [dict(r) for r in conn.execute("SELECT * FROM company_data_records WHERE company_id = ? ORDER BY id DESC LIMIT 40", (company_id,)).fetchall()]
        filings = [dict(r) for r in conn.execute("SELECT * FROM filing_records WHERE company_id = ? ORDER BY filing_date DESC LIMIT 25", (company_id,)).fetchall()]
        financials = [dict(r) for r in conn.execute("SELECT * FROM financial_observations WHERE company_id = ? ORDER BY reporting_period DESC, metric_name ASC", (company_id,)).fetchall()]
        market = [dict(r) for r in conn.execute("SELECT * FROM market_observations WHERE company_id = ? ORDER BY observed_at DESC LIMIT 20", (company_id,)).fetchall()]
        news = [dict(r) for r in conn.execute("SELECT * FROM news_articles WHERE company_id = ? ORDER BY id DESC LIMIT 20", (company_id,)).fetchall()]
        events = [dict(r) for r in conn.execute("SELECT * FROM corporate_events WHERE company_id = ? ORDER BY retrieved_at DESC, id DESC LIMIT 40", (company_id,)).fetchall()]

    for p in provenance:
        p["freshness"] = compute_freshness_label(p.get("retrieved_at"))
    intelligence = build_company_intelligence(comp, identifiers, financials, filings, news, events)

    field_freshness = {
        "profile": compute_freshness_label(comp.get("updated_at")),
        "filings": compute_freshness_label(filings[0]["retrieved_at"] if filings else None),
        "financials": compute_freshness_label(financials[0]["retrieved_at"] if financials else None),
        "news": compute_freshness_label(news[0]["retrieved_at"] if news else None),
        "market_data": compute_freshness_label(market[0]["retrieved_at"] if market else None),
    }

    return {
        "company": comp,
        "field_freshness": field_freshness,
        "identifiers": identifiers,
        "aliases": aliases,
        "relationships": relationships,
        "provenance": provenance,
        "conflicts_count": sum(1 for p in provenance if p.get("is_conflict")),
        "filings": filings,
        "financials": financials,
        "market": market,
        "news": news,
        "events": events,
        "intelligence": intelligence,
    }


@router.post("/companies/{company_id}/refresh")
def refresh_company(company_id: int, _user: dict = Depends(get_current_user)):
    """Actively refreshes SEC filings, XBRL financial facts & GDELT news for one company."""
    with get_conn() as conn:
        comp = conn.execute("SELECT * FROM companies WHERE id = ?", (company_id,)).fetchone()
        if not comp:
            raise HTTPException(status_code=404, detail="Company not found.")
        comp_name = comp["canonical_name"]
        cik_row = conn.execute("SELECT id_value FROM company_identifiers WHERE company_id = ? AND id_type = 'CIK'", (company_id,)).fetchone()

    new_filings = 0
    new_financials = 0
    new_news = 0
    new_events = 0
    news_warning = None

    pending_events: list[dict[str, Any]] = []

    if cik_row:
        sec_data = fetch_sec_filings_and_facts(cik_row["id_value"], company_id=company_id)
        prof = sec_data.get("profile") or {}
        with get_conn() as conn:
            conn.execute(
                """
                UPDATE companies
                SET industry = COALESCE(NULLIF(?, ''), industry),
                    sic_code = COALESCE(NULLIF(?, ''), sic_code),
                    website_url = COALESCE(NULLIF(?, ''), website_url),
                    updated_at = datetime('now')
                WHERE id = ?
                """,
                (prof.get("industry", ""), prof.get("sic_code", ""), prof.get("website_url", ""), company_id),
            )
            for fn in prof.get("former_names") or []:
                conn.execute("INSERT OR IGNORE INTO company_aliases (company_id, alias_name, alias_type, source_provider) VALUES (?, ?, 'former_name', 'sec_edgar')", (company_id, fn))

            for fl in sec_data.get("filings") or []:
                cur = conn.execute(
                    """
                    INSERT OR IGNORE INTO filing_records (
                        company_id, accession_no, form_type, filing_date, report_date, description, document_url, source_provider
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (company_id, fl["accession_no"], fl["form_type"], fl["filing_date"], fl["report_date"], fl["description"], fl["document_url"], fl["source_provider"]),
                )
                if cur.rowcount > 0:
                    new_filings += 1
                    # Queue corporate event for major filings (10-K, 10-Q, 8-K) to ingest outside this transaction
                    if fl["form_type"] in ("10-K", "10-Q", "8-K"):
                        pending_events.append({
                            "company_id": company_id,
                            "dedup_key": f"sec-{fl['accession_no']}",
                            "event_category": "Filing",
                            "importance": "High" if fl["form_type"] == "10-K" else "Medium",
                            "title": f"SEC Form {fl['form_type']} filed",
                            "description": f"{comp_name} filed {fl['form_type']} ({fl['description']}).",
                            "source_provider": "sec_edgar",
                            "source_url": fl["document_url"],
                            "event_date": fl["report_date"] or fl["filing_date"],
                            "published_at": fl["filing_date"],
                            "verification_status": "officially_disclosed",
                            "is_simulated": False,
                        })

            for obs in sec_data.get("financials") or []:
                cur = conn.execute(
                    """
                    INSERT OR IGNORE INTO financial_observations (
                        company_id, metric_name, metric_value, currency, unit, reporting_period,
                        period_end, form_type, source_provider, source_url, verification_status
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'officially_disclosed')
                    """,
                    (
                        company_id, obs["metric_name"], obs["metric_value"], obs["currency"], obs["unit"],
                        obs["reporting_period"], obs["period_end"], obs["form_type"], obs["source_provider"], obs["source_url"],
                    ),
                )
                if cur.rowcount > 0:
                    new_financials += 1

    # GDELT global news (resilient fallback)
    articles, news_warning = fetch_gdelt_company_news(comp_name, limit=8, company_id=company_id)
    with get_conn() as conn:
        for a in articles:
            cur = conn.execute(
                """
                INSERT OR IGNORE INTO news_articles (
                    company_id, dedup_hash, title, summary, url, source_name, source_provider,
                    category, sentiment, sentiment_score, relevance_score, published_at, is_simulated
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0)
                """,
                (
                    company_id, a["dedup_hash"], a["title"], a["summary"], a["url"], a["source_name"],
                    a["source_provider"], a["category"], a["sentiment"], a["sentiment_score"], a["relevance_score"], a["published_at"],
                ),
            )
            if cur.rowcount > 0:
                new_news += 1
                if a["relevance_score"] >= 0.8:
                    pending_events.append({
                        "company_id": company_id,
                        "dedup_key": f"news-{a['dedup_hash']}",
                        "event_category": a["category"],
                        "importance": "Medium",
                        "title": a["title"],
                        "description": f"Source: {a['source_name']} (sentiment: {a['sentiment']}).",
                        "source_provider": "gdelt",
                        "source_url": a["url"],
                        "published_at": a["published_at"],
                        "verification_status": "news_mention",
                        "is_simulated": False,
                    })

    # Ingest queued events outside DB write transactions to avoid SQLite self-locking
    for ev_kwargs in pending_events:
        ev = ingest_corporate_event(**ev_kwargs)
        if ev:
            new_events += 1

    return {
        "company_id": company_id,
        "new_filings": new_filings,
        "new_financials": new_financials,
        "new_news": new_news,
        "new_events": new_events,
        "news_warning": news_warning,
        "refreshed_at": datetime.now(timezone.utc).isoformat(),
    }


# ---------------- 3. COMPARE ----------------
@router.post("/compare")
def compare_companies(payload: CompareRequest, _user: dict = Depends(get_current_user)):
    items = []
    for cid in payload.company_ids:
        try:
            items.append(get_company_profile(cid, _user))
        except HTTPException:
            continue
    return {"companies": items}


# ---------------- 4. GLOBAL ACTIVITY MONITOR & REAL-TIME SSE ----------------
@router.get("/activity")
def get_activity(
    country: str | None = None,
    industry: str | None = None,
    category: str | None = None,
    importance: str | None = None,
    include_simulated: bool = True,
    limit: int = Query(default=50, ge=1, le=200),
    _user: dict = Depends(get_current_user),
):
    load_snapshot_if_empty()
    with get_conn() as conn:
        sql = """
            SELECT e.*, c.canonical_name AS company_name, c.country_code, c.industry
            FROM corporate_events e
            JOIN companies c ON c.id = e.company_id
            WHERE 1=1
        """
        params: list[Any] = []
        if not include_simulated:
            sql += " AND e.is_simulated = 0"
        if country:
            sql += " AND UPPER(c.country_code) = ?"
            params.append(country.upper())
        if industry:
            sql += " AND LOWER(c.industry) LIKE ?"
            params.append(f"%{industry.lower()}%")
        if category and category != "ALL":
            sql += " AND e.event_category = ?"
            params.append(category)
        if importance and importance != "ALL":
            sql += " AND e.importance = ?"
            params.append(importance)
        sql += " ORDER BY e.id DESC LIMIT ?"
        params.append(limit)
        events = [dict(r) for r in conn.execute(sql, params).fetchall()]
    return {"events": events, "last_event_at": get_last_event_at()}


@router.get("/stream")
async def stream_events():
    """Server-Sent Events live stream (heartbeats every 2s + instant company_event pushes)."""
    q = subscribe()

    async def event_gen():
        try:
            yield f"event: connected\ndata: {json.dumps({'status': 'live', 'server_ts': datetime.now(timezone.utc).isoformat()})}\n\n"
            while True:
                try:
                    msg = await asyncio.wait_for(q.get(), timeout=2.0)
                    yield f"event: {msg['event']}\ndata: {json.dumps(msg['data'])}\n\n"
                except asyncio.TimeoutError:
                    yield f"event: heartbeat\ndata: {json.dumps({'server_ts': datetime.now(timezone.utc).isoformat(), 'last_event_at': get_last_event_at()})}\n\n"
        finally:
            unsubscribe(q)

    return StreamingResponse(
        event_gen(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "Connection": "keep-alive", "X-Accel-Buffering": "no"},
    )


@router.post("/demo/emit")
def trigger_demo_event(payload: DemoEmitRequest, _user: dict = Depends(get_current_user)):
    ev = emit_simulated_demo_event(payload.company_id)
    return {"event": ev, "notice": "SIMULATED DEMONSTRATION EVENT — strictly labelled and separated from real data."}


# ---------------- 5. PROVIDERS HEALTH & ADMIN ----------------
@router.get("/providers")
def list_providers(_user: dict = Depends(get_current_user)):
    with get_conn() as conn:
        providers = [dict(r) for r in conn.execute("SELECT * FROM data_sources ORDER BY requires_api_key ASC, display_name ASC").fetchall()]
        history = [dict(r) for r in conn.execute("SELECT * FROM data_refresh_history ORDER BY id DESC LIMIT 30").fetchall()]
    return {"providers": providers, "refresh_history": history}


@router.patch("/providers/{provider_key}")
def toggle_provider(provider_key: str, payload: ProviderToggle, _user: dict = Depends(get_current_user)):
    with get_conn() as conn:
        row = conn.execute("SELECT provider_key FROM data_sources WHERE provider_key = ?", (provider_key,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Provider not found.")
        if payload.refresh_interval_sec is not None:
            conn.execute(
                "UPDATE data_sources SET enabled = ?, refresh_interval_sec = ? WHERE provider_key = ?",
                (1 if payload.enabled else 0, payload.refresh_interval_sec, provider_key),
            )
        else:
            conn.execute("UPDATE data_sources SET enabled = ? WHERE provider_key = ?", (1 if payload.enabled else 0, provider_key))
        updated = dict(conn.execute("SELECT * FROM data_sources WHERE provider_key = ?", (provider_key,)).fetchone())
    return {"provider": updated}


@router.post("/providers/{provider_key}/test")
def run_provider_test(provider_key: str, _user: dict = Depends(get_current_user)):
    return test_provider_connection(provider_key)


# ---------------- 6. WATCHLISTS, ALERTS & NOTIFICATIONS ----------------
@router.get("/watchlists")
def list_watchlists(user: dict = Depends(get_current_user)):
    with get_conn() as conn:
        wls = [dict(r) for r in conn.execute("SELECT * FROM watchlists WHERE user_id = ? ORDER BY id DESC", (user["id"],)).fetchall()]
        for w in wls:
            w["items"] = [
                dict(it)
                for it in conn.execute(
                    """
                    SELECT c.id, c.canonical_name, c.country_code, c.entity_type, c.status, c.industry, c.updated_at, c.is_simulated
                    FROM watchlist_items wi
                    JOIN companies c ON c.id = wi.company_id
                    WHERE wi.watchlist_id = ?
                    ORDER BY wi.id DESC
                    """,
                    (w["id"],),
                ).fetchall()
            ]
    return {"watchlists": wls}


@router.post("/watchlists")
def create_watchlist(payload: WatchlistCreate, user: dict = Depends(get_current_user)):
    with get_conn() as conn:
        cur = conn.execute(
            "INSERT INTO watchlists (user_id, name, description) VALUES (?, ?, ?)",
            (user["id"], payload.name.strip(), payload.description.strip()),
        )
        row = dict(conn.execute("SELECT * FROM watchlists WHERE id = ?", (int(cur.lastrowid),)).fetchone())
        row["items"] = []
    return {"watchlist": row}


@router.post("/watchlists/{wl_id}/items")
def add_watchlist_item(wl_id: int, payload: WatchlistItemAdd, user: dict = Depends(get_current_user)):
    with get_conn() as conn:
        wl = conn.execute("SELECT id FROM watchlists WHERE id = ? AND user_id = ?", (wl_id, user["id"])).fetchone()
        if not wl:
            raise HTTPException(status_code=404, detail="Watchlist not found.")
        conn.execute(
            "INSERT OR IGNORE INTO watchlist_items (watchlist_id, company_id, user_id) VALUES (?, ?, ?)",
            (wl_id, payload.company_id, user["id"]),
        )
    return {"added": True}


@router.delete("/watchlists/{wl_id}/items/{company_id}")
def remove_watchlist_item(wl_id: int, company_id: int, user: dict = Depends(get_current_user)):
    with get_conn() as conn:
        conn.execute("DELETE FROM watchlist_items WHERE watchlist_id = ? AND company_id = ? AND user_id = ?", (wl_id, company_id, user["id"]))
    return {"removed": True}


@router.get("/alerts")
def list_alerts(user: dict = Depends(get_current_user)):
    with get_conn() as conn:
        rows = [
            dict(r)
            for r in conn.execute(
                """
                SELECT a.*, c.canonical_name AS company_name
                FROM alert_rules a
                LEFT JOIN companies c ON c.id = a.company_id
                WHERE a.user_id = ?
                ORDER BY a.id DESC
                """,
                (user["id"],),
            ).fetchall()
        ]
    return {"alerts": rows}


@router.post("/alerts")
def create_alert(payload: AlertRuleCreate, user: dict = Depends(get_current_user)):
    with get_conn() as conn:
        cur = conn.execute(
            "INSERT INTO alert_rules (user_id, company_id, event_category, min_importance, price_threshold) VALUES (?, ?, ?, ?, ?)",
            (user["id"], payload.company_id, payload.event_category, payload.min_importance, payload.price_threshold),
        )
        row = dict(conn.execute("SELECT * FROM alert_rules WHERE id = ?", (int(cur.lastrowid),)).fetchone())
    return {"alert": row}


@router.delete("/alerts/{alert_id}")
def delete_alert(alert_id: int, user: dict = Depends(get_current_user)):
    with get_conn() as conn:
        conn.execute("DELETE FROM alert_rules WHERE id = ? AND user_id = ?", (alert_id, user["id"]))
    return {"deleted": True}


@router.get("/notifications")
def list_notifications(user: dict = Depends(get_current_user)):
    with get_conn() as conn:
        rows = [dict(r) for r in conn.execute("SELECT * FROM notifications WHERE user_id = ? ORDER BY id DESC LIMIT 50", (user["id"],)).fetchall()]
        unread = conn.execute("SELECT COUNT(*) FROM notifications WHERE user_id = ? AND is_read = 0", (user["id"],)).fetchone()[0]
    return {"notifications": rows, "unread_count": int(unread)}


@router.post("/notifications/{nid}/read")
def mark_read(nid: int, user: dict = Depends(get_current_user)):
    with get_conn() as conn:
        conn.execute("UPDATE notifications SET is_read = 1 WHERE id = ? AND user_id = ?", (nid, user["id"]))
    return {"ok": True}


@router.post("/notifications/read-all")
def mark_all_read(user: dict = Depends(get_current_user)):
    with get_conn() as conn:
        conn.execute("UPDATE notifications SET is_read = 1 WHERE user_id = ?", (user["id"],))
    return {"ok": True}
