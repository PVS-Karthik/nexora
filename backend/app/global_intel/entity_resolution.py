"""Deterministic Entity Resolution & Source Conflict Preservation.

Merges records ONLY on authoritative identifiers (LEI, CIK, TICKER, exact official
domain, or Wikidata QID). Never blindly merges two companies with similar names.
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from ..db import get_conn


def resolve_or_create_company(candidate: dict[str, Any], is_simulated: bool = False) -> int:
    identifiers: list[dict[str, str]] = candidate.get("identifiers") or []
    domain = (candidate.get("official_domain") or "").strip().lower() or None

    with get_conn() as conn:
        company_id: int | None = None

        # Match STRICTLY on authoritative identifier equality
        for ident in identifiers:
            id_type = ident.get("id_type")
            id_value = ident.get("id_value")
            if not id_type or not id_value:
                continue
            row = conn.execute(
                "SELECT company_id FROM company_identifiers WHERE id_type = ? AND id_value = ?",
                (id_type, str(id_value)),
            ).fetchone()
            if row:
                company_id = int(row["company_id"])
                break

        # Secondary exact official domain match (only when non-empty & same simulation flag)
        if company_id is None and domain:
            row = conn.execute(
                "SELECT id FROM companies WHERE LOWER(official_domain) = ? AND is_simulated = ?",
                (domain, 1 if is_simulated else 0),
            ).fetchone()
            if row:
                company_id = int(row["id"])

        now = datetime.now(timezone.utc).isoformat()
        if company_id is None:
            cur = conn.execute(
                """
                INSERT INTO companies (
                    canonical_name, legal_name, entity_type, country_code, country_name,
                    industry, sic_code, official_domain, website_url, headquarters, summary,
                    status, status_evidence, is_simulated, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    candidate.get("canonical_name") or "Unknown Entity",
                    candidate.get("legal_name"),
                    candidate.get("entity_type") or "unknown",
                    candidate.get("country_code"),
                    candidate.get("country_name"),
                    candidate.get("industry"),
                    candidate.get("sic_code"),
                    domain,
                    candidate.get("website_url"),
                    candidate.get("headquarters"),
                    candidate.get("summary"),
                    candidate.get("status") or "unknown",
                    candidate.get("status_evidence"),
                    1 if is_simulated else 0,
                    now,
                ),
            )
            company_id = int(cur.lastrowid)
        else:
            # Fill missing fields without blindly overwriting authoritative records
            existing = conn.execute("SELECT * FROM companies WHERE id = ?", (company_id,)).fetchone()
            if existing:
                conn.execute(
                    """
                    UPDATE companies
                    SET industry = COALESCE(NULLIF(industry, ''), ?),
                        website_url = COALESCE(NULLIF(website_url, ''), ?),
                        headquarters = COALESCE(NULLIF(headquarters, ''), ?),
                        summary = COALESCE(NULLIF(summary, ''), ?),
                        updated_at = ?
                    WHERE id = ?
                    """,
                    (
                        candidate.get("industry"),
                        candidate.get("website_url"),
                        candidate.get("headquarters"),
                        candidate.get("summary"),
                        now,
                        company_id,
                    ),
                )

        # Persist identifiers (deduped)
        source_provider = candidate.get("source_provider") or "manual"
        source_url = candidate.get("source_url")
        for ident in identifiers:
            if not ident.get("id_type") or not ident.get("id_value"):
                continue
            conn.execute(
                """
                INSERT OR IGNORE INTO company_identifiers (
                    company_id, id_type, id_value, authority, source_provider, source_url, retrieved_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    company_id,
                    ident["id_type"],
                    str(ident["id_value"]),
                    ident.get("authority") or source_provider,
                    source_provider,
                    source_url,
                    now,
                ),
            )

        # Preserve aliases
        for alias in candidate.get("aliases") or []:
            if alias and str(alias).strip():
                conn.execute(
                    "INSERT OR IGNORE INTO company_aliases (company_id, alias_name, source_provider) VALUES (?, ?, ?)",
                    (company_id, str(alias).strip()[:160], source_provider),
                )

        # Preserve field-level provenance & detect source conflicts!
        for field in ("status", "country_code", "industry", "headquarters"):
            val = candidate.get(field)
            if not val:
                continue
            val_s = str(val).strip()
            other = conn.execute(
                """
                SELECT field_value FROM company_data_records
                WHERE company_id = ? AND field_name = ? AND source_provider != ?
                ORDER BY id DESC LIMIT 1
                """,
                (company_id, field, source_provider),
            ).fetchone()
            conflict = 1 if (other and other["field_value"].lower() != val_s.lower()) else 0
            conn.execute(
                """
                INSERT INTO company_data_records (
                    company_id, field_name, field_value, source_provider, source_url,
                    retrieved_at, published_at, verification_status, confidence, data_origin, is_conflict
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    company_id,
                    field,
                    val_s,
                    source_provider,
                    source_url,
                    now,
                    candidate.get("last_update"),
                    candidate.get("verification_status") or "reported",
                    0.95 if source_provider in ("sec_edgar", "gleif") else 0.72,
                    "officially_disclosed" if source_provider in ("sec_edgar", "gleif") else "reported",
                    conflict,
                ),
            )

        return company_id
