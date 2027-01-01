"""Extensible global company data provider registry with rate limiting,
exponential backoff, request tracking, and honest availability reporting.
"""
from __future__ import annotations

import hashlib
import os
import time
from datetime import datetime, timezone
from typing import Any

import httpx

from ..db import get_conn
from ..services.consumer import classify_sentiment

USER_AGENT = "NEXORA-BI-Research/2.0 (student-research@example.com)"

# In-memory per-provider rate-limit timestamps & SEC ticker cache
_LAST_CALL: dict[str, float] = {}
_SEC_TICKERS_CACHE: dict[str, Any] = {"loaded_at": 0.0, "rows": []}

PROVIDER_REGISTRY_SEED = [
    {
        "provider_key": "gleif",
        "display_name": "GLEIF Global LEI Registry",
        "category": "Registry",
        "requires_api_key": 0,
        "api_key_configured": 1,
        "refresh_interval_sec": 86400,
        "rate_limit_note": "Public REST API (~60 req/min polite limit)",
        "coverage_note": "2M+ legal entities globally (public & private) with LEI, country, status, aliases & parent relations.",
        "freshness_policy": "Daily / on-demand",
    },
    {
        "provider_key": "sec_edgar",
        "display_name": "SEC EDGAR (US Filings & XBRL)",
        "category": "Filings & Financials",
        "requires_api_key": 0,
        "api_key_configured": 1,
        "refresh_interval_sec": 3600,
        "rate_limit_note": "Official fair access: max 10 req/sec with descriptive User-Agent",
        "coverage_note": "US publicly listed companies & ADRs: 10-K, 10-Q, 8-K filings & XBRL financials.",
        "freshness_policy": "Hourly / on-demand",
    },
    {
        "provider_key": "wikidata",
        "display_name": "Wikidata Entity Knowledge Graph",
        "category": "Enrichment",
        "requires_api_key": 0,
        "api_key_configured": 1,
        "refresh_interval_sec": 86400,
        "rate_limit_note": "Public MediaWiki API with polite throttling",
        "coverage_note": "Global descriptions, official websites, headquarters & aliases (crowdsourced; secondary source).",
        "freshness_policy": "Periodic / on-demand",
    },
    {
        "provider_key": "gdelt",
        "display_name": "GDELT Doc 2.0 News API",
        "category": "News",
        "requires_api_key": 0,
        "api_key_configured": 1,
        "refresh_interval_sec": 1800,
        "rate_limit_note": "Public news index; intermittent TLS timeouts handled gracefully",
        "coverage_note": "Global multilingual news articles mentioning tracked companies.",
        "freshness_policy": "Every 30 min / on-demand",
    },
    {
        "provider_key": "companies_house",
        "display_name": "UK Companies House",
        "category": "Registry",
        "requires_api_key": 1,
        "api_key_configured": 1 if os.getenv("COMPANIES_HOUSE_API_KEY") else 0,
        "refresh_interval_sec": 86400,
        "rate_limit_note": "600 requests per 5 min (requires free API key)",
        "coverage_note": "All UK-registered public and private companies.",
        "freshness_policy": "Daily (when key configured)",
    },
    {
        "provider_key": "opencorporates",
        "display_name": "OpenCorporates",
        "category": "Registry",
        "requires_api_key": 1,
        "api_key_configured": 1 if os.getenv("OPENCORPORATES_API_TOKEN") else 0,
        "refresh_interval_sec": 86400,
        "rate_limit_note": "Token-gated API (requires paid/academic API key)",
        "coverage_note": "140+ jurisdictions globally when licensed key is configured.",
        "freshness_policy": "Daily (when key configured)",
    },
    {
        "provider_key": "market_data",
        "display_name": "Market Quotes (Finnhub / Alpha Vantage)",
        "category": "Market Data",
        "requires_api_key": 1,
        "api_key_configured": 1 if (os.getenv("FINNHUB_API_KEY") or os.getenv("ALPHA_VANTAGE_API_KEY")) else 0,
        "refresh_interval_sec": 60,
        "rate_limit_note": "Free tiers typically delayed or 5–60 req/min",
        "coverage_note": "Live/delayed stock quotes only when API key is provided; never simulated in Real mode.",
        "freshness_policy": "Delayed / EOD (key required)",
    },
]


def seed_providers() -> None:
    with get_conn() as conn:
        for p in PROVIDER_REGISTRY_SEED:
            conn.execute(
                """
                INSERT INTO data_sources (
                    provider_key, display_name, category, enabled, requires_api_key,
                    api_key_configured, refresh_interval_sec, rate_limit_note, coverage_note, freshness_policy
                ) VALUES (?, ?, ?, 1, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(provider_key) DO UPDATE SET
                    api_key_configured = excluded.api_key_configured
                """,
                (
                    p["provider_key"],
                    p["display_name"],
                    p["category"],
                    p["requires_api_key"],
                    p["api_key_configured"],
                    p["refresh_interval_sec"],
                    p["rate_limit_note"],
                    p["coverage_note"],
                    p["freshness_policy"],
                ),
            )


def _is_enabled(provider_key: str) -> bool:
    with get_conn() as conn:
        row = conn.execute("SELECT enabled FROM data_sources WHERE provider_key = ?", (provider_key,)).fetchone()
    return bool(row["enabled"]) if row else True


def _record_provider_metric(provider_key: str, ok: bool, duration_ms: int, records_fetched: int = 0, records_inserted: int = 0, error: str | None = None, company_id: int | None = None) -> None:
    now = datetime.now(timezone.utc).isoformat()
    with get_conn() as conn:
        if ok:
            conn.execute(
                """
                UPDATE data_sources
                SET last_success_at = ?, total_requests = total_requests + 1
                WHERE provider_key = ?
                """,
                (now, provider_key),
            )
        else:
            conn.execute(
                """
                UPDATE data_sources
                SET last_error_at = ?, last_error_message = ?, total_requests = total_requests + 1, total_errors = total_errors + 1
                WHERE provider_key = ?
                """,
                (now, (error or "Request failed")[:300], provider_key),
            )
        conn.execute(
            """
            INSERT INTO data_refresh_history (
                provider_key, company_id, status, records_fetched, records_inserted, error_message, duration_ms
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (provider_key, company_id, "ok" if ok else "error", records_fetched, records_inserted, error, duration_ms),
        )


def _polite_get(provider_key: str, url: str, params: dict[str, Any] | None = None, min_interval: float = 0.25, timeout: float = 9.0, retries: int = 2) -> httpx.Response:
    last = _LAST_CALL.get(provider_key, 0.0)
    elapsed = time.time() - last
    if elapsed < min_interval:
        time.sleep(min_interval - elapsed)

    last_exc: Exception | None = None
    for attempt in range(retries):
        try:
            _LAST_CALL[provider_key] = time.time()
            with httpx.Client(timeout=timeout, follow_redirects=True) as client:
                res = client.get(url, params=params, headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
                if res.status_code == 429:
                    time.sleep(0.8 * (2**attempt))
                    continue
                res.raise_for_status()
                return res
        except Exception as exc:
            last_exc = exc
            if attempt < retries - 1:
                time.sleep(0.4 * (2**attempt))
    raise last_exc or RuntimeError(f"{provider_key} failed")


# ---------------- 1. GLEIF GLOBAL LEI REGISTRY ----------------
def search_gleif(query: str, country_code: str | None = None, limit: int = 8) -> list[dict[str, Any]]:
    if not _is_enabled("gleif"):
        return []
    t0 = time.time()
    try:
        # Support direct 20-char LEI lookup or legal name filter
        q = query.strip()
        if len(q) == 20 and q.isalnum():
            params = {"filter[lei]": q.upper(), "page[size]": str(limit)}
        else:
            params = {"filter[fulltext]": q, "page[size]": str(limit)}
            if country_code:
                params["filter[entity.legalAddress.country]"] = country_code.upper()
        res = _polite_get("gleif", "https://api.gleif.org/api/v1/lei-records", params=params, timeout=10.0)
        data = res.json().get("data") or []
        results = []
        for item in data:
            attrs = item.get("attributes") or {}
            ent = attrs.get("entity") or {}
            addr = ent.get("legalAddress") or {}
            reg_id = attrs.get("registration") or {}
            lei = item.get("id") or attrs.get("lei")
            legal_name = (ent.get("legalName") or {}).get("name") or ""
            other_names = [n.get("name") for n in (ent.get("otherNames") or []) if n.get("name")]
            city = addr.get("city") or ""
            country = addr.get("country") or ""
            results.append(
                {
                    "canonical_name": legal_name,
                    "legal_name": legal_name,
                    "entity_type": "corporation",
                    "country_code": country,
                    "country_name": country,
                    "headquarters": ", ".join(x for x in (city, country) if x),
                    "status": (ent.get("status") or "unknown").lower(),
                    "status_evidence": f"GLEIF registration status: {(reg_id.get('status') or '').upper()}",
                    "identifiers": [{"id_type": "LEI", "id_value": lei, "authority": "GLEIF"}],
                    "aliases": other_names,
                    "source_provider": "gleif",
                    "source_url": f"https://search.gleif.org/#/record/{lei}",
                    "verification_status": "officially_disclosed",
                    "last_update": reg_id.get("lastUpdateDate"),
                }
            )
        _record_provider_metric("gleif", True, int((time.time() - t0) * 1000), len(results), 0)
        return results
    except Exception as exc:
        _record_provider_metric("gleif", False, int((time.time() - t0) * 1000), error=f"{type(exc).__name__}: {exc}")
        return []


# ---------------- 2. SEC EDGAR ----------------
def _get_sec_tickers() -> list[dict[str, Any]]:
    now = time.time()
    if _SEC_TICKERS_CACHE["rows"] and now - _SEC_TICKERS_CACHE["loaded_at"] < 86400:
        return _SEC_TICKERS_CACHE["rows"]
    res = _polite_get("sec_edgar", "https://www.sec.gov/files/company_tickers.json", timeout=12.0)
    raw = res.json()
    rows = []
    for entry in raw.values():
        rows.append(
            {
                "cik": str(entry.get("cik_str", "")).zfill(10),
                "ticker": str(entry.get("ticker", "")).upper(),
                "title": str(entry.get("title", "")),
            }
        )
    _SEC_TICKERS_CACHE["loaded_at"] = now
    _SEC_TICKERS_CACHE["rows"] = rows
    return rows


def search_sec_edgar(query: str, limit: int = 8) -> list[dict[str, Any]]:
    if not _is_enabled("sec_edgar"):
        return []
    t0 = time.time()
    try:
        rows = _get_sec_tickers()
        ql = query.strip().lower()
        exact = [r for r in rows if r["ticker"].lower() == ql or r["cik"].lstrip("0") == ql.lstrip("0")]
        prefix = [r for r in rows if r not in exact and (r["title"].lower().startswith(ql) or r["ticker"].lower().startswith(ql))]
        contains = [r for r in rows if r not in exact and r not in prefix and ql in r["title"].lower()]
        matches = (exact + prefix + contains)[:limit]
        out = [
            {
                "canonical_name": m["title"],
                "legal_name": m["title"],
                "entity_type": "public",
                "country_code": "US",
                "country_name": "United States",
                "headquarters": "United States (SEC Filer)",
                "status": "active",
                "status_evidence": f"Active SEC EDGAR filer CIK {m['cik']}",
                "identifiers": [
                    {"id_type": "CIK", "id_value": m["cik"], "authority": "SEC"},
                    {"id_type": "TICKER", "id_value": m["ticker"], "authority": "US-EXCHANGE"},
                ],
                "aliases": [m["ticker"]],
                "source_provider": "sec_edgar",
                "source_url": f"https://www.sec.gov/edgar/browse/?CIK={m['cik']}",
                "verification_status": "officially_disclosed",
            }
            for m in matches
        ]
        _record_provider_metric("sec_edgar", True, int((time.time() - t0) * 1000), len(out), 0)
        return out
    except Exception as exc:
        _record_provider_metric("sec_edgar", False, int((time.time() - t0) * 1000), error=f"{type(exc).__name__}: {exc}")
        return []


def fetch_sec_filings_and_facts(cik: str, company_id: int | None = None) -> dict[str, Any]:
    if not _is_enabled("sec_edgar"):
        return {"filings": [], "financials": [], "profile": {}}
    cik_pad = str(cik).zfill(10)
    t0 = time.time()
    try:
        sub_res = _polite_get("sec_edgar", f"https://data.sec.gov/submissions/CIK{cik_pad}.json", timeout=12.0)
        sub = sub_res.json()
        recent = (sub.get("filings") or {}).get("recent") or {}
        forms = recent.get("form") or []
        dates = recent.get("filingDate") or []
        rep_dates = recent.get("reportDate") or []
        accs = recent.get("accessionNumber") or []
        docs = recent.get("primaryDocument") or []
        descs = recent.get("primaryDocDescription") or []

        filings = []
        cik_num = str(int(cik_pad))
        for i in range(min(len(forms), 20)):
            acc = accs[i]
            acc_nodash = acc.replace("-", "")
            doc = docs[i] if i < len(docs) else ""
            filings.append(
                {
                    "accession_no": acc,
                    "form_type": forms[i],
                    "filing_date": dates[i] if i < len(dates) else None,
                    "report_date": rep_dates[i] if i < len(rep_dates) else None,
                    "description": descs[i] if i < len(descs) and descs[i] else f"SEC Form {forms[i]}",
                    "document_url": f"https://www.sec.gov/Archives/edgar/data/{cik_num}/{acc_nodash}/{doc}",
                    "source_provider": "sec_edgar",
                }
            )

        # Real XBRL Financial Facts (Annual 10-K values)
        financials = []
        try:
            facts_res = _polite_get("sec_edgar", f"https://data.sec.gov/api/xbrl/companyfacts/CIK{cik_pad}.json", timeout=14.0)
            us_gaap = (facts_res.json().get("facts") or {}).get("us-gaap") or {}
            from datetime import date as _date

            metric_candidates = {
                "Revenue": (["RevenueFromContractWithCustomerExcludingAssessedTax", "Revenues", "SalesRevenueNet"], True),
                "Net Income": (["NetIncomeLoss"], True),
                "Total Assets": (["Assets"], False),
                "Cash & Equivalents": (["CashAndCashEquivalentsAtCarryingValue"], False),
            }
            for label, (tags, is_flow) in metric_candidates.items():
                by_fy: dict[str, dict[str, Any]] = {}
                for tag in tags:
                    units_usd = (us_gaap.get(tag) or {}).get("units", {}).get("USD") or []
                    for u in units_usd:
                        if u.get("form") != "10-K" or u.get("fp") != "FY" or u.get("val") is None:
                            continue
                        end_s = u.get("end") or ""
                        if len(end_s) < 10:
                            continue
                        if is_flow:
                            # Skip quarterly comparative rows embedded in 10-K filings (must span ~1 fiscal year)
                            frame = str(u.get("frame") or "")
                            if any(q in frame for q in ("Q1", "Q2", "Q3", "Q4")):
                                continue
                            start_s = u.get("start") or ""
                            if len(start_s) >= 10:
                                try:
                                    days = (_date.fromisoformat(end_s[:10]) - _date.fromisoformat(start_s[:10])).days
                                except ValueError:
                                    continue
                                if not (330 <= days <= 400):
                                    continue
                        fy = end_s[:4]
                        filed_s = u.get("filed") or ""
                        prev = by_fy.get(fy)
                        if prev is None or (end_s, filed_s) > (prev.get("end", ""), prev.get("filed", "")):
                            by_fy[fy] = u
                for fy in sorted(by_fy.keys(), reverse=True)[:6]:
                    obs = by_fy[fy]
                    financials.append(
                        {
                            "metric_name": label,
                            "metric_value": float(obs["val"]),
                            "currency": "USD",
                            "unit": "USD",
                            "reporting_period": f"FY{fy}",
                            "period_end": obs.get("end"),
                            "form_type": "10-K",
                            "source_provider": "sec_edgar",
                            "source_url": f"https://www.sec.gov/edgar/browse/?CIK={cik_pad}",
                        }
                    )
        except Exception:
            pass

        profile = {
            "industry": sub.get("sicDescription") or "",
            "sic_code": sub.get("sic") or "",
            "website_url": sub.get("website") or "",
            "former_names": [f.get("name") for f in (sub.get("formerNames") or []) if f.get("name")],
            "tickers": sub.get("tickers") or [],
            "exchanges": sub.get("exchanges") or [],
        }
        _record_provider_metric("sec_edgar", True, int((time.time() - t0) * 1000), len(filings) + len(financials), 0, company_id=company_id)
        return {"filings": filings, "financials": financials, "profile": profile}
    except Exception as exc:
        _record_provider_metric("sec_edgar", False, int((time.time() - t0) * 1000), error=f"{type(exc).__name__}: {exc}", company_id=company_id)
        return {"filings": [], "financials": [], "profile": {}}


# ---------------- 3. WIKIDATA ----------------
def search_wikidata(query: str, limit: int = 5) -> list[dict[str, Any]]:
    if not _is_enabled("wikidata"):
        return []
    t0 = time.time()
    try:
        res = _polite_get(
            "wikidata",
            "https://www.wikidata.org/w/api.php",
            params={"action": "wbsearchentities", "search": query, "language": "en", "format": "json", "limit": str(limit)},
            timeout=8.0,
        )
        items = res.json().get("search") or []
        out = []
        for it in items:
            desc = (it.get("description") or "")
            qid = it.get("id")
            out.append(
                {
                    "canonical_name": it.get("label") or query,
                    "legal_name": it.get("label") or query,
                    "entity_type": "unknown",
                    "summary": desc,
                    "identifiers": [{"id_type": "WIKIDATA", "id_value": qid, "authority": "Wikidata"}],
                    "aliases": it.get("aliases") or [],
                    "source_provider": "wikidata",
                    "source_url": f"https://www.wikidata.org/wiki/{qid}",
                    "verification_status": "reported",
                }
            )
        _record_provider_metric("wikidata", True, int((time.time() - t0) * 1000), len(out), 0)
        return out
    except Exception as exc:
        _record_provider_metric("wikidata", False, int((time.time() - t0) * 1000), error=f"{type(exc).__name__}: {exc}")
        return []


# ---------------- 4. GDELT GLOBAL NEWS ----------------
def fetch_gdelt_company_news(query: str, limit: int = 8, company_id: int | None = None) -> tuple[list[dict[str, Any]], str | None]:
    if not _is_enabled("gdelt"):
        return [], "GDELT provider is disabled."
    t0 = time.time()
    try:
        res = _polite_get(
            "gdelt",
            "https://api.gdeltproject.org/api/v2/doc/doc",
            params={"query": query, "mode": "ArtList", "maxrecords": str(limit), "format": "json", "sort": "DateDesc"},
            timeout=6.5,
            retries=1,
        )
        raw_articles = res.json().get("articles") or []
        out = []
        ql = query.lower()
        for a in raw_articles:
            title = (a.get("title") or "").strip()
            url = (a.get("url") or "").strip()
            if not title or not url:
                continue
            sentiment, score = classify_sentiment(title)
            relevance = 0.9 if ql in title.lower() else 0.55
            cat = "Financial" if any(k in title.lower() for k in ("earnings", "revenue", "stock", "quarter", "profit", "shares")) else (
                "M&A" if any(k in title.lower() for k in ("acquir", "merger", "buyout")) else (
                    "Product" if any(k in title.lower() for k in ("launch", "unveil", "release", "ai ")) else (
                        "Regulatory" if any(k in title.lower() for k in ("lawsuit", "regulat", "sec ", "fine", "antitrust")) else "Corporate"
                    )
                )
            )
            dedup = hashlib.sha256(f"{url}|{title.lower()}".encode("utf-8")).hexdigest()[:24]
            out.append(
                {
                    "dedup_hash": dedup,
                    "title": title,
                    "summary": a.get("sourcecountry") or "",
                    "url": url,
                    "source_name": a.get("domain") or "News",
                    "source_provider": "gdelt",
                    "category": cat,
                    "sentiment": sentiment,
                    "sentiment_score": score,
                    "relevance_score": relevance,
                    "published_at": a.get("seendate") or "",
                }
            )
        _record_provider_metric("gdelt", True, int((time.time() - t0) * 1000), len(out), 0, company_id=company_id)
        return out, None
    except Exception as exc:
        msg = f"GDELT unreachable ({type(exc).__name__}). No news fabricated."
        _record_provider_metric("gdelt", False, int((time.time() - t0) * 1000), error=msg, company_id=company_id)
        return [], msg


def test_provider_connection(provider_key: str) -> dict[str, Any]:
    if provider_key == "gleif":
        rows = search_gleif("Apple", limit=1)
        return {"ok": bool(rows), "sample_count": len(rows), "provider_key": provider_key}
    if provider_key == "sec_edgar":
        rows = search_sec_edgar("AAPL", limit=1)
        return {"ok": bool(rows), "sample_count": len(rows), "provider_key": provider_key}
    if provider_key == "wikidata":
        rows = search_wikidata("Microsoft", limit=1)
        return {"ok": bool(rows), "sample_count": len(rows), "provider_key": provider_key}
    if provider_key == "gdelt":
        rows, err = fetch_gdelt_company_news("Microsoft", limit=1)
        return {"ok": err is None, "sample_count": len(rows), "error": err, "provider_key": provider_key}
    if provider_key in ("companies_house", "opencorporates", "market_data"):
        with get_conn() as conn:
            row = conn.execute("SELECT api_key_configured FROM data_sources WHERE provider_key = ?", (provider_key,)).fetchone()
        configured = bool(row and row["api_key_configured"])
        return {
            "ok": configured,
            "provider_key": provider_key,
            "message": "Configured" if configured else "Requires API key in backend environment variables (not configured).",
        }
    return {"ok": False, "provider_key": provider_key, "message": "Unknown provider."}
