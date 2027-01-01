"""Idempotent real-world MNC seeder using official public APIs (SEC EDGAR, GLEIF, Wikidata).

Fetches ZERO fabricated data: every identifier, filing, financial observation, and event
is pulled directly from SEC EDGAR / GLEIF / Wikidata and stored with is_simulated = 0.
"""
from __future__ import annotations

import logging
from typing import Any

from ..db import get_conn
from .entity_resolution import resolve_or_create_company
from .events import ingest_corporate_event
from .providers import (
    fetch_sec_filings_and_facts,
    search_gleif,
    search_sec_edgar,
    search_wikidata,
)

logger = logging.getLogger("nexora.seed_mncs")

# Major global public companies with official US SEC EDGAR tickers (incl. ADRs across US/IN/JP/EU/TW/UK)
SEC_MNCS: list[tuple[str, str, str]] = [
    ("AAPL", "US", "United States"),
    ("MSFT", "US", "United States"),
    ("NVDA", "US", "United States"),
    ("GOOGL", "US", "United States"),
    ("AMZN", "US", "United States"),
    ("META", "US", "United States"),
    ("TSLA", "US", "United States"),
    ("JPM", "US", "United States"),
    ("WMT", "US", "United States"),
    ("V", "US", "United States"),
    ("LLY", "US", "United States"),
    ("NFLX", "US", "United States"),
    ("KO", "US", "United States"),
    ("INFY", "IN", "India"),
    ("WIT", "IN", "India"),
    ("HDB", "IN", "India"),
    ("IBN", "IN", "India"),
    ("TSM", "TW", "Taiwan"),
    ("SONY", "JP", "Japan"),
    ("TM", "JP", "Japan"),
    ("SAP", "DE", "Germany"),
    ("ASML", "NL", "Netherlands"),
    ("ACN", "IE", "Ireland"),
    ("SHEL", "GB", "United Kingdom"),
    ("UL", "GB", "United Kingdom"),
]

# Non-US global MNCs indexed via exact GLEIF legalName / display label
GLEIF_MNCS: list[tuple[str, str, str | None]] = [
    ("Tata Consultancy Services Limited", "IN", None),
    ("Reliance Industries Limited", "IN", None),
    ("Siemens Aktiengesellschaft", "DE", None),
    ("Samsung Electronics Co., Ltd.", "KR", "Samsung Electronics Co., Ltd."),
]


def _prefer_exact_gleif(hits: list[dict[str, Any]], query: str) -> dict[str, Any] | None:
    if not hits:
        return None
    ql = query.lower().strip()
    first_word = ql.split()[0]
    bad_words = ("trust", "provident", "gratuity", "welfare", "pension", "fund", "etf", "employee")
    scored = []
    for h in hits:
        nm = (h.get("canonical_name") or "").lower()
        exact = 0 if nm == ql else (1 if nm.startswith(ql) else (2 if first_word in nm else 3))
        is_bad = 1 if any(w in nm for w in bad_words) else 0
        scored.append((is_bad, exact, len(nm), h))
    scored.sort(key=lambda t: (t[0], t[1], t[2]))
    best = scored[0]
    if best[0] == 1 or (best[1] == 3 and not any(ch >= "\uac00" for ch in (best[3].get("canonical_name") or ""))):
        return None
    return best[3]


def seed_global_mncs(enrich_sec_facts: bool = True, max_sec: int = 25) -> dict[str, Any]:
    """Seeds real global MNCs from SEC EDGAR, GLEIF, and Wikidata without fabricating any records."""
    seeded_ids: list[int] = []
    enriched_filings = 0
    enriched_financials = 0
    events_created = 0
    errors: list[str] = []

    for ticker, home_cc, home_country in SEC_MNCS[:max_sec]:
        try:
            hits = search_sec_edgar(ticker, limit=3)
            exact = next(
                (
                    h
                    for h in hits
                    if any(i["id_type"] == "TICKER" and i["id_value"].upper() == ticker.upper() for i in h.get("identifiers", []))
                ),
                hits[0] if hits else None,
            )
            if not exact:
                errors.append(f"SEC lookup returned no match for {ticker}")
                continue
            # Annotate true home jurisdiction for international ADRs listed on US exchanges
            if home_cc != "US":
                exact["country_code"] = home_cc
                exact["country_name"] = home_country
                exact["headquarters"] = f"{home_country} (US SEC ADR: {ticker})"
            cid = resolve_or_create_company(exact, is_simulated=False)
            seeded_ids.append(cid)

            if enrich_sec_facts:
                cik = next((i["id_value"] for i in exact.get("identifiers", []) if i["id_type"] == "CIK"), None)
                if not cik:
                    continue
                with get_conn() as conn:
                    existing_fin = conn.execute("SELECT COUNT(*) AS c FROM financial_observations WHERE company_id = ?", (cid,)).fetchone()["c"]
                    existing_fil = conn.execute("SELECT COUNT(*) AS c FROM filing_records WHERE company_id = ?", (cid,)).fetchone()["c"]
                if existing_fin >= 8 and existing_fil >= 10:
                    continue

                sec_data = fetch_sec_filings_and_facts(cik, company_id=cid)
                prof = sec_data.get("profile") or {}
                pending_events: list[dict[str, Any]] = []
                with get_conn() as conn:
                    conn.execute(
                        """
                        UPDATE companies
                        SET industry = COALESCE(NULLIF(?, ''), industry),
                            sic_code = COALESCE(NULLIF(?, ''), sic_code),
                            website_url = COALESCE(NULLIF(?, ''), website_url),
                            country_code = ?,
                            country_name = ?,
                            updated_at = datetime('now')
                        WHERE id = ?
                        """,
                        (prof.get("industry", ""), prof.get("sic_code", ""), prof.get("website_url", ""), home_cc, home_country, cid),
                    )
                    for fn in prof.get("former_names") or []:
                        conn.execute(
                            "INSERT OR IGNORE INTO company_aliases (company_id, alias_name, alias_type, source_provider) VALUES (?, ?, 'former_name', 'sec_edgar')",
                            (cid, fn),
                        )
                    added_major_event = False
                    for fl in sec_data.get("filings") or []:
                        cur = conn.execute(
                            """
                            INSERT OR IGNORE INTO filing_records (
                                company_id, accession_no, form_type, filing_date, report_date, description, document_url, source_provider
                            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                            """,
                            (cid, fl["accession_no"], fl["form_type"], fl["filing_date"], fl["report_date"], fl["description"], fl["document_url"], fl["source_provider"]),
                        )
                        if cur.rowcount > 0:
                            enriched_filings += 1
                            if not added_major_event and fl["form_type"] in ("10-K", "20-F", "10-Q", "8-K", "6-K"):
                                added_major_event = True
                                pending_events.append(
                                    {
                                        "company_id": cid,
                                        "dedup_key": f"sec-{fl['accession_no']}",
                                        "event_category": "Filing",
                                        "importance": "High" if fl["form_type"] in ("10-K", "20-F") else "Medium",
                                        "title": f"SEC Form {fl['form_type']} filed",
                                        "description": f"{exact['canonical_name']} filed official Form {fl['form_type']} ({fl['description']}).",
                                        "source_provider": "sec_edgar",
                                        "source_url": fl["document_url"],
                                        "event_date": fl["report_date"] or fl["filing_date"],
                                        "published_at": fl["filing_date"],
                                        "verification_status": "officially_disclosed",
                                        "is_simulated": False,
                                    }
                                )
                    for obs in sec_data.get("financials") or []:
                        cur = conn.execute(
                            """
                            INSERT OR IGNORE INTO financial_observations (
                                company_id, metric_name, metric_value, currency, unit, reporting_period,
                                period_end, form_type, source_provider, source_url, verification_status
                            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'officially_disclosed')
                            """,
                            (
                                cid,
                                obs["metric_name"],
                                obs["metric_value"],
                                obs["currency"],
                                obs["unit"],
                                obs["reporting_period"],
                                obs["period_end"],
                                obs["form_type"],
                                obs["source_provider"],
                                obs["source_url"],
                            ),
                        )
                        if cur.rowcount > 0:
                            enriched_financials += 1

                for ev in pending_events:
                    if ingest_corporate_event(**ev):
                        events_created += 1
        except Exception as exc:
            logger.warning("Failed seeding SEC MNC %s: %s", ticker, exc)
            errors.append(f"{ticker}: {type(exc).__name__}: {exc}")

    # Non-US MNCs via GLEIF / Wikidata
    for query, cc, display_override in GLEIF_MNCS:
        try:
            g_hits = search_gleif(query, country_code=cc, limit=10)
            best = _prefer_exact_gleif(g_hits, query)
            if best:
                if display_override and best.get("canonical_name") != display_override:
                    best.setdefault("aliases", []).append(best["canonical_name"])
                    best["canonical_name"] = display_override
                best["entity_type"] = "public"
                cid = resolve_or_create_company(best, is_simulated=False)
                seeded_ids.append(cid)
            else:
                w_hits = search_wikidata(query, limit=3)
                if w_hits:
                    w = w_hits[0]
                    w["country_code"] = w.get("country_code") or cc
                    w["entity_type"] = "public"
                    cid = resolve_or_create_company(w, is_simulated=False)
                    seeded_ids.append(cid)
        except Exception as exc:
            logger.warning("Failed seeding GLEIF MNC %s: %s", query, exc)
            errors.append(f"{query}: {type(exc).__name__}: {exc}")

    return {
        "companies_seeded": len(set(seeded_ids)),
        "new_filings": enriched_filings,
        "new_financials": enriched_financials,
        "new_events": events_created,
        "errors": errors,
    }
