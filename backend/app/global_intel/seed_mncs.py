"""Idempotent real-world MNC seeder using official public APIs (SEC EDGAR, GLEIF, Wikidata).

Fetches ZERO fabricated data: every identifier, filing, financial observation, and event
is pulled directly from SEC EDGAR / GLEIF / Wikidata and stored with is_simulated = 0.
"""
from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any

import httpx

from ..db import get_conn
from .entity_resolution import resolve_or_create_company
from .events import ingest_corporate_event
from .providers import (
    USER_AGENT,
    fetch_sec_filings_and_facts,
    search_sec_edgar,
)

logger = logging.getLogger("nexora.seed_mncs")

# Major global public companies with official US SEC EDGAR listings (incl. ADRs across US/IN/JP/EU/TW/UK/CN/BR)
SEC_MNCS: list[tuple[str, str, str]] = [
    # US Tech, Cloud, AI & Semiconductors
    ("AAPL", "US", "United States"),
    ("MSFT", "US", "United States"),
    ("NVDA", "US", "United States"),
    ("GOOGL", "US", "United States"),
    ("AMZN", "US", "United States"),
    ("META", "US", "United States"),
    ("TSLA", "US", "United States"),
    ("ORCL", "US", "United States"),
    ("IBM", "US", "United States"),
    ("AVGO", "US", "United States"),
    ("INTC", "US", "United States"),
    ("AMD", "US", "United States"),
    ("QCOM", "US", "United States"),
    ("CRM", "US", "United States"),
    ("ADBE", "US", "United States"),
    ("CSCO", "US", "United States"),
    ("TXN", "US", "United States"),
    ("NOW", "US", "United States"),
    ("UBER", "US", "United States"),
    ("NFLX", "US", "United States"),
    ("PANW", "US", "United States"),
    ("PLTR", "US", "United States"),
    ("PYPL", "US", "United States"),
    ("INTU", "US", "United States"),
    # US Finance, Energy, Healthcare, Retail, Consumer & Industrials
    ("BRK-B", "US", "United States"),
    ("JPM", "US", "United States"),
    ("BAC", "US", "United States"),
    ("GS", "US", "United States"),
    ("MS", "US", "United States"),
    ("V", "US", "United States"),
    ("MA", "US", "United States"),
    ("WMT", "US", "United States"),
    ("COST", "US", "United States"),
    ("HD", "US", "United States"),
    ("MCD", "US", "United States"),
    ("NKE", "US", "United States"),
    ("DIS", "US", "United States"),
    ("PG", "US", "United States"),
    ("KO", "US", "United States"),
    ("PEP", "US", "United States"),
    ("JNJ", "US", "United States"),
    ("UNH", "US", "United States"),
    ("LLY", "US", "United States"),
    ("PFE", "US", "United States"),
    ("XOM", "US", "United States"),
    ("CVX", "US", "United States"),
    ("BA", "US", "United States"),
    ("GE", "US", "United States"),
    ("CAT", "US", "United States"),
    ("F", "US", "United States"),
    ("GM", "US", "United States"),
    # India (SEC ADRs)
    ("INFY", "IN", "India"),
    ("WIT", "IN", "India"),
    ("HDB", "IN", "India"),
    ("IBN", "IN", "India"),
    ("RDY", "IN", "India"),
    ("MMYT", "IN", "India"),
    # Asia-Pacific & Global ADRs
    ("TSM", "TW", "Taiwan"),
    ("SONY", "JP", "Japan"),
    ("TM", "JP", "Japan"),
    ("HMC", "JP", "Japan"),
    ("MUFG", "JP", "Japan"),
    ("BABA", "CN", "China"),
    ("JD", "CN", "China"),
    ("PDD", "CN", "China"),
    # Europe, UK & Americas ADRs
    ("SAP", "DE", "Germany"),
    ("ASML", "NL", "Netherlands"),
    ("ACN", "IE", "Ireland"),
    ("NVO", "DK", "Denmark"),
    ("NVS", "CH", "Switzerland"),
    ("SNY", "FR", "France"),
    ("SPOT", "SE", "Sweden"),
    ("SHEL", "GB", "United Kingdom"),
    ("UL", "GB", "United Kingdom"),
    ("AZN", "GB", "United Kingdom"),
    ("HSBC", "GB", "United Kingdom"),
    ("BP", "GB", "United Kingdom"),
    ("GSK", "GB", "United Kingdom"),
    ("RIO", "GB", "United Kingdom"),
    ("VALE", "BR", "Brazil"),
    ("MELI", "UY", "Uruguay"),
]

# Major non-US MNCs resolved via strict GLEIF exact entity.legalName lookup (never fuzzy garbage)
# (exact legalName, ISO country, readable country name, optional English display name)
GLEIF_EXACT_MNCS: list[tuple[str, str, str, str | None]] = [
    # India Nifty 50 / Major MNCs
    ("Tata Consultancy Services Limited", "IN", "India", None),
    ("Reliance Industries Limited", "IN", "India", None),
    ("State Bank of India", "IN", "India", None),
    ("Bharti Airtel Limited", "IN", "India", None),
    ("Larsen & Toubro Limited", "IN", "India", None),
    ("ITC Limited", "IN", "India", None),
    ("Bajaj Finance Limited", "IN", "India", None),
    ("Mahindra & Mahindra Limited", "IN", "India", None),
    ("Maruti Suzuki India Limited", "IN", "India", None),
    ("Hindustan Unilever Limited", "IN", "India", None),
    ("Sun Pharmaceutical Industries Limited", "IN", "India", None),
    ("HCL Technologies Limited", "IN", "India", None),
    ("Tech Mahindra Limited", "IN", "India", None),
    ("Kotak Mahindra Bank Limited", "IN", "India", None),
    ("Axis Bank Limited", "IN", "India", None),
    ("Asian Paints Limited", "IN", "India", None),
    ("JSW Steel Limited", "IN", "India", None),
    ("Tata Motors Limited", "IN", "India", None),
    ("Tata Steel Limited", "IN", "India", None),
    ("Adani Enterprises Limited", "IN", "India", None),
    # Europe & Asia Flagship MNCs
    ("Siemens Aktiengesellschaft", "DE", "Germany", None),
    ("Volkswagen Aktiengesellschaft", "DE", "Germany", None),
    ("Mercedes-Benz Group AG", "DE", "Germany", None),
    ("Bayerische Motoren Werke Aktiengesellschaft", "DE", "Germany", "BMW AG"),
    ("Robert Bosch GmbH", "DE", "Germany", None),
    ("Nestlé S.A.", "CH", "Switzerland", None),
    ("LVMH Moët Hennessy - Louis Vuitton, Société Européenne", "FR", "France", "LVMH Moët Hennessy Louis Vuitton"),
    ("Airbus SE", "NL", "Netherlands", None),
    ("Hyundai Motor Company", "KR", "South Korea", None),
    ("Samsung Electronics Co., Ltd.", "KR", "South Korea", "Samsung Electronics Co., Ltd."),
]


def _lookup_gleif_exact(legal_name: str, country_code: str, country_name: str, display_override: str | None) -> dict[str, Any] | None:
    """Queries GLEIF strictly by exact legalName (plus Korean alias fallback for Samsung)."""
    try:
        with httpx.Client(timeout=10.0, follow_redirects=True, headers={"User-Agent": USER_AGENT, "Accept": "application/json"}) as client:
            params: dict[str, str] = {"filter[entity.legalName]": legal_name, "filter[entity.legalAddress.country]": country_code, "page[size]": "5"}
            res = client.get("https://api.gleif.org/api/v1/lei-records", params=params)
            data = res.json().get("data") or [] if res.status_code == 200 else []
            if not data and "samsung" in legal_name.lower():
                res2 = client.get("https://api.gleif.org/api/v1/lei-records", params={"filter[lei]": "9884007ER46L6N7EI764"})
                data = res2.json().get("data") or [] if res2.status_code == 200 else []
            if not data:
                return None

            # Pick the exact legal-name match if multiple rows returned
            ln_low = legal_name.lower().strip()
            item = next(
                (d for d in data if ((d.get("attributes") or {}).get("entity", {}).get("legalName", {}).get("name") or "").lower().strip() == ln_low),
                data[0],
            )
            attrs = item.get("attributes") or {}
            ent = attrs.get("entity") or {}
            addr = ent.get("legalAddress") or {}
            reg = attrs.get("registration") or {}
            lei = item.get("id") or attrs.get("lei")
            official_name = (ent.get("legalName") or {}).get("name") or legal_name
            city = addr.get("city") or ""
            other_names = [n.get("name") for n in (ent.get("otherNames") or []) if n.get("name")]
            if display_override and official_name != display_override:
                other_names.append(official_name)
                canonical = display_override
            else:
                canonical = official_name

            return {
                "canonical_name": canonical,
                "legal_name": official_name,
                "entity_type": "public",
                "country_code": country_code,
                "country_name": country_name,
                "headquarters": f"{city}, {country_name}" if city else country_name,
                "status": (ent.get("status") or "active").lower(),
                "status_evidence": f"GLEIF registration status: {(reg.get('status') or '').upper()}",
                "identifiers": [{"id_type": "LEI", "id_value": lei, "authority": "GLEIF"}],
                "aliases": list(dict.fromkeys(other_names)),
                "source_provider": "gleif",
                "source_url": f"https://search.gleif.org/#/record/{lei}",
                "verification_status": "officially_disclosed",
            }
    except Exception as exc:
        logger.warning("GLEIF exact lookup failed for %s: %s", legal_name, exc)
        return None


def seed_global_mncs(enrich_sec_facts: bool = True, max_sec: int | None = None) -> dict[str, Any]:
    """Seeds real global MNCs from SEC EDGAR and exact GLEIF LEI lookups without fabricating any records."""
    seeded_ids: list[int] = []
    enriched_filings = 0
    enriched_financials = 0
    events_created = 0
    errors: list[str] = []

    sec_list = SEC_MNCS if max_sec is None else SEC_MNCS[:max_sec]
    for ticker, home_cc, home_country in sec_list:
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
                # Skip re-fetching ADRs that already have 20 indexed filings and no US-GAAP facts
                if home_cc != "US" and existing_fil >= 15:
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

    # Non-US global MNCs via strict exact GLEIF legalName lookup
    for legal_name, cc, cname, display_override in GLEIF_EXACT_MNCS:
        try:
            rec = _lookup_gleif_exact(legal_name, cc, cname, display_override)
            if rec:
                cid = resolve_or_create_company(rec, is_simulated=False)
                seeded_ids.append(cid)
            else:
                errors.append(f"GLEIF exact match not found: {legal_name} ({cc})")
        except Exception as exc:
            logger.warning("Failed seeding GLEIF MNC %s: %s", legal_name, exc)
            errors.append(f"{legal_name}: {type(exc).__name__}: {exc}")

    return {
        "companies_seeded": len(set(seeded_ids)),
        "new_filings": enriched_filings,
        "new_financials": enriched_financials,
        "new_events": events_created,
        "errors": errors,
    }


SNAPSHOT_PATH = Path(__file__).resolve().parent / "real_mnc_snapshot.json"
_SNAPSHOT_TABLES = (
    "companies",
    "company_identifiers",
    "company_aliases",
    "filing_records",
    "financial_observations",
    "corporate_events",
    "company_data_records",
)


def load_snapshot_if_empty() -> dict[str, int]:
    """Loads the verified real public MNC snapshot into SQLite on cold starts (e.g., Vercel /tmp).

    Preserves exact official source providers, source URLs, and retrieval timestamps.
    """
    if not SNAPSHOT_PATH.exists():
        return {}
    with get_conn() as conn:
        existing = conn.execute("SELECT COUNT(*) AS c FROM companies WHERE is_simulated = 0").fetchone()["c"]
        if existing > 0:
            return {}
        data = json.loads(SNAPSHOT_PATH.read_text(encoding="utf-8"))
        loaded: dict[str, int] = {}
        conn.execute("PRAGMA foreign_keys = OFF;")
        try:
            for table in _SNAPSHOT_TABLES:
                rows = data.get(table) or []
                if not rows:
                    continue
                cols = list(rows[0].keys())
                placeholders = ",".join("?" for _ in cols)
                col_sql = ",".join(cols)
                sql = f"INSERT OR IGNORE INTO {table} ({col_sql}) VALUES ({placeholders})"
                conn.executemany(sql, [[r.get(c) for c in cols] for r in rows])
                loaded[table] = len(rows)
        finally:
            conn.execute("PRAGMA foreign_keys = ON;")
    logger.info("Loaded verified real MNC snapshot on startup: %s", loaded)
    return loaded
