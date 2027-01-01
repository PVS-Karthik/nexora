"""Global Real-Time Company Intelligence schema extension (SQLite mirror of Supabase RLS schema).

Adds 18 relational tables for worldwide discovery, entity resolution, field-level
freshness/source trust, filings, financial/market observations, news, events,
watchlists, alerts, notifications, provider health, and refresh audit history.
"""
from __future__ import annotations

from ..db import get_conn


def init_global_tables() -> None:
    with get_conn() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS companies (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                canonical_name TEXT NOT NULL,
                legal_name TEXT,
                entity_type TEXT NOT NULL DEFAULT 'unknown' CHECK (entity_type IN ('public','private','startup','corporation','unknown')),
                country_code TEXT,
                country_name TEXT,
                industry TEXT,
                sic_code TEXT,
                official_domain TEXT,
                website_url TEXT,
                headquarters TEXT,
                summary TEXT,
                status TEXT NOT NULL DEFAULT 'unknown',
                status_evidence TEXT,
                is_simulated INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL DEFAULT (datetime('now')),
                updated_at TEXT NOT NULL DEFAULT (datetime('now'))
            );

            CREATE TABLE IF NOT EXISTS company_identifiers (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                company_id INTEGER NOT NULL,
                id_type TEXT NOT NULL,
                id_value TEXT NOT NULL,
                authority TEXT,
                source_provider TEXT NOT NULL,
                source_url TEXT,
                retrieved_at TEXT NOT NULL DEFAULT (datetime('now')),
                UNIQUE (id_type, id_value),
                FOREIGN KEY (company_id) REFERENCES companies(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS company_aliases (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                company_id INTEGER NOT NULL,
                alias_name TEXT NOT NULL,
                alias_type TEXT NOT NULL DEFAULT 'former_or_alt',
                source_provider TEXT NOT NULL,
                UNIQUE (company_id, alias_name),
                FOREIGN KEY (company_id) REFERENCES companies(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS company_relationships (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                company_id INTEGER NOT NULL,
                related_name TEXT NOT NULL,
                related_lei TEXT,
                relationship_type TEXT NOT NULL,
                source_provider TEXT NOT NULL,
                source_url TEXT,
                retrieved_at TEXT NOT NULL DEFAULT (datetime('now')),
                FOREIGN KEY (company_id) REFERENCES companies(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS data_sources (
                provider_key TEXT PRIMARY KEY,
                display_name TEXT NOT NULL,
                category TEXT NOT NULL,
                enabled INTEGER NOT NULL DEFAULT 1,
                requires_api_key INTEGER NOT NULL DEFAULT 0,
                api_key_configured INTEGER NOT NULL DEFAULT 0,
                refresh_interval_sec INTEGER NOT NULL DEFAULT 3600,
                rate_limit_note TEXT NOT NULL DEFAULT '',
                coverage_note TEXT NOT NULL DEFAULT '',
                freshness_policy TEXT NOT NULL DEFAULT 'Periodic',
                last_success_at TEXT,
                last_error_at TEXT,
                last_error_message TEXT,
                total_requests INTEGER NOT NULL DEFAULT 0,
                total_errors INTEGER NOT NULL DEFAULT 0
            );

            CREATE TABLE IF NOT EXISTS company_data_records (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                company_id INTEGER NOT NULL,
                field_name TEXT NOT NULL,
                field_value TEXT NOT NULL,
                source_provider TEXT NOT NULL,
                source_url TEXT,
                retrieved_at TEXT NOT NULL DEFAULT (datetime('now')),
                published_at TEXT,
                reporting_period TEXT,
                verification_status TEXT NOT NULL DEFAULT 'reported',
                confidence REAL NOT NULL DEFAULT 0.85,
                data_origin TEXT NOT NULL DEFAULT 'officially_disclosed',
                is_conflict INTEGER NOT NULL DEFAULT 0,
                FOREIGN KEY (company_id) REFERENCES companies(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS financial_observations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                company_id INTEGER NOT NULL,
                metric_name TEXT NOT NULL,
                metric_value REAL NOT NULL,
                currency TEXT NOT NULL DEFAULT 'USD',
                unit TEXT NOT NULL DEFAULT 'currency',
                reporting_period TEXT NOT NULL,
                period_end TEXT,
                form_type TEXT,
                source_provider TEXT NOT NULL,
                source_url TEXT,
                verification_status TEXT NOT NULL DEFAULT 'officially_disclosed',
                retrieved_at TEXT NOT NULL DEFAULT (datetime('now')),
                UNIQUE (company_id, metric_name, reporting_period, source_provider),
                FOREIGN KEY (company_id) REFERENCES companies(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS market_observations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                company_id INTEGER NOT NULL,
                ticker TEXT NOT NULL,
                price REAL NOT NULL,
                price_change REAL,
                change_pct REAL,
                volume REAL,
                market_cap REAL,
                currency TEXT NOT NULL DEFAULT 'USD',
                latency_label TEXT NOT NULL DEFAULT 'Delayed / Cached',
                observed_at TEXT NOT NULL,
                source_provider TEXT NOT NULL,
                source_url TEXT,
                is_simulated INTEGER NOT NULL DEFAULT 0,
                retrieved_at TEXT NOT NULL DEFAULT (datetime('now')),
                FOREIGN KEY (company_id) REFERENCES companies(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS news_articles (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                company_id INTEGER,
                dedup_hash TEXT NOT NULL UNIQUE,
                title TEXT NOT NULL,
                summary TEXT,
                url TEXT NOT NULL,
                source_name TEXT NOT NULL,
                source_provider TEXT NOT NULL,
                category TEXT NOT NULL DEFAULT 'General',
                sentiment TEXT NOT NULL DEFAULT 'Neutral',
                sentiment_score REAL NOT NULL DEFAULT 0.0,
                relevance_score REAL NOT NULL DEFAULT 0.5,
                published_at TEXT,
                retrieved_at TEXT NOT NULL DEFAULT (datetime('now')),
                is_simulated INTEGER NOT NULL DEFAULT 0,
                FOREIGN KEY (company_id) REFERENCES companies(id) ON DELETE SET NULL
            );

            CREATE TABLE IF NOT EXISTS filing_records (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                company_id INTEGER NOT NULL,
                accession_no TEXT NOT NULL,
                form_type TEXT NOT NULL,
                filing_date TEXT,
                report_date TEXT,
                description TEXT,
                document_url TEXT NOT NULL,
                source_provider TEXT NOT NULL,
                retrieved_at TEXT NOT NULL DEFAULT (datetime('now')),
                UNIQUE (company_id, accession_no),
                FOREIGN KEY (company_id) REFERENCES companies(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS corporate_events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                company_id INTEGER NOT NULL,
                dedup_key TEXT NOT NULL UNIQUE,
                event_category TEXT NOT NULL,
                importance TEXT NOT NULL DEFAULT 'Medium' CHECK (importance IN ('Critical','High','Medium','Low')),
                title TEXT NOT NULL,
                description TEXT NOT NULL,
                event_date TEXT,
                published_at TEXT,
                retrieved_at TEXT NOT NULL DEFAULT (datetime('now')),
                source_provider TEXT NOT NULL,
                source_url TEXT,
                verification_status TEXT NOT NULL DEFAULT 'verified',
                is_simulated INTEGER NOT NULL DEFAULT 0,
                FOREIGN KEY (company_id) REFERENCES companies(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS watchlists (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                name TEXT NOT NULL,
                description TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL DEFAULT (datetime('now')),
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS watchlist_items (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                watchlist_id INTEGER NOT NULL,
                company_id INTEGER NOT NULL,
                user_id INTEGER NOT NULL,
                added_at TEXT NOT NULL DEFAULT (datetime('now')),
                UNIQUE (watchlist_id, company_id),
                FOREIGN KEY (watchlist_id) REFERENCES watchlists(id) ON DELETE CASCADE,
                FOREIGN KEY (company_id) REFERENCES companies(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS alert_rules (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                company_id INTEGER,
                event_category TEXT NOT NULL,
                min_importance TEXT NOT NULL DEFAULT 'Medium',
                price_threshold REAL,
                enabled INTEGER NOT NULL DEFAULT 1,
                created_at TEXT NOT NULL DEFAULT (datetime('now')),
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
                FOREIGN KEY (company_id) REFERENCES companies(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS notifications (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                company_id INTEGER,
                event_id INTEGER,
                title TEXT NOT NULL,
                body TEXT NOT NULL,
                importance TEXT NOT NULL DEFAULT 'Medium',
                is_read INTEGER NOT NULL DEFAULT 0,
                is_simulated INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL DEFAULT (datetime('now')),
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
                FOREIGN KEY (company_id) REFERENCES companies(id) ON DELETE SET NULL
            );

            CREATE TABLE IF NOT EXISTS data_refresh_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                provider_key TEXT NOT NULL,
                company_id INTEGER,
                status TEXT NOT NULL,
                records_fetched INTEGER NOT NULL DEFAULT 0,
                records_inserted INTEGER NOT NULL DEFAULT 0,
                error_message TEXT,
                duration_ms INTEGER NOT NULL DEFAULT 0,
                started_at TEXT NOT NULL DEFAULT (datetime('now'))
            );

            CREATE TABLE IF NOT EXISTS event_processing_log (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                dedup_key TEXT NOT NULL UNIQUE,
                event_type TEXT NOT NULL,
                company_id INTEGER,
                processed_at TEXT NOT NULL DEFAULT (datetime('now'))
            );

            CREATE INDEX IF NOT EXISTS idx_companies_name ON companies(canonical_name);
            CREATE INDEX IF NOT EXISTS idx_companies_country ON companies(country_code);
            CREATE INDEX IF NOT EXISTS idx_ident_lookup ON company_identifiers(id_type, id_value);
            CREATE INDEX IF NOT EXISTS idx_events_company_date ON corporate_events(company_id, retrieved_at DESC);
            CREATE INDEX IF NOT EXISTS idx_events_cat ON corporate_events(event_category, is_simulated);
            CREATE INDEX IF NOT EXISTS idx_filings_company ON filing_records(company_id, filing_date DESC);
            CREATE INDEX IF NOT EXISTS idx_fin_obs_company ON financial_observations(company_id, reporting_period DESC);
            CREATE INDEX IF NOT EXISTS idx_notif_user ON notifications(user_id, is_read, id DESC);
            """
        )
