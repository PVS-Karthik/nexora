# NEXORA v2.0 — Automated Test & Live Verification Report

Date: 2027-01-01  
Environment: Windows · Python 3.14.10 · Node.js v24.22.3

## 1. Automated Pytest Suite (`pytest tests/ -v`)
Result: **9 / 9 PASSED** (`15.50s`, re-run after SQLite lock, search ranking, and XBRL duration fixes)

### Internal BI Suite (`tests/test_nexora_backend.py`)
- `test_health` — **PASSED**
- `test_sentiment_classification` — **PASSED**
- `test_predictive_handles_small_dataset` — **PASSED**
- `test_financial_and_scenario_math` — **PASSED**
- `test_csv_validation_flags_missing_required` — **PASSED**
- `test_full_end_to_end_demo_flow` — **PASSED** (7-stage pipeline, holdout MAE/RMSE/MAPE, Decision AI, BI chat, scenario delta, `%PDF` export, CSV export, invalid `.exe` rejection, cross-user tenant isolation)

### Global Real-Time Company Intelligence (`tests/test_global_intel.py`)
- `test_entity_resolution_never_merges_by_similar_name_only` — **PASSED** (distinct LEIs stay separate; identical LEI merges cleanly)
- `test_event_deduplication_and_freshness_labels` — **PASSED** (duplicate `dedup_key` rejected idempotently; freshness states verified)
- `test_global_providers_watchlists_alerts_and_simulated_separation` — **PASSED** (7 providers registered & toggleable, alert rule triggers notification on simulated event, `include_simulated=false` strictly hides simulated data, mark-all-read works, live SEC EDGAR + GLEIF search for `AAPL` succeeds)

## 2. Live Real-API & End-to-End Verification (v2.0)
- **Backend Health:** `GET /api/health` → `200 OK` (`version: "2.0.0"`, `database_mode: "local-sqlite-demo"`)
- **SSE Live Stream:** `GET /api/global/stream` → `200 text/event-stream; charset=utf-8` (`event: connected`, `status: "live"`)
- **Apple Inc. (`AAPL`, CIK `0000320193`) Real SEC EDGAR Refresh:**
  - Ranked **#1** in `GET /api/global/search?q=AAPL` ahead of ETFs/trusts
  - Indexed **20** real SEC filings (latest Form `4` on `2026-12-30`), **24** annual 10-K XBRL observations (FY2021–FY2026):
    - FY2026 Revenue: **`$478.83B`** · Net Income: **`$132.18B`** (end `2026-09-26`)
    - FY2025 Revenue: **`$416.16B`** · Net Income: **`$112.01B`** (end `2025-09-27`)
    - FY2024 Revenue: **`$391.04B`** · Net Income: **`$93.74B`** (end `2024-09-28`)
    - FY2023 Revenue: **`$383.29B`** · Net Income: **`$97.00B`** (end `2023-09-30`)
    - FY2022 Revenue: **`$394.33B`** · Net Income: **`$99.80B`** (end `2022-09-24`)
    - FY2021 Revenue: **`$365.82B`** · Net Income: **`$94.68B`** (end `2021-09-25`)
    - YoY Revenue Change: **`+15.1%`** · Risk Level: **`Low`**
  - **Idempotent Deduplication Verified:** 2nd refresh returned `new_filings: 0, new_financials: 0, new_events: 0`
  - **Strict Real vs Simulated Separation:** `GET /api/global/activity?include_simulated=false` returned `1` real SEC event with `0` simulated events leaked
- **Infosys (`IN`):** Returned Indian GLEIF LEI entities + NYSE ADR `Infosys Ltd` (`CIK: 0001067491`, `TICKER: INFY`)
- **Bugs Caught & Fixed During Live Testing:**
  1. `sqlite3.OperationalError: database is locked` in `refresh_company` (was calling `ingest_corporate_event` inside an open write transaction) — fixed by queuing events outside the `with get_conn()` block + adding `timeout=30.0` / `PRAGMA busy_timeout = 30000`.
  2. SEC XBRL `fetch_sec_filings_and_facts` stopped at legacy `Revenues` (FY2016–FY2018) and picked 90-day quarterly comparative rows inside 10-K filings (inflating YoY to `+200.8%`) — fixed by merging across ASC 606 `RevenueFromContractWithCustomerExcludingAssessedTax` + `Revenues` + `SalesRevenueNet` and filtering flow metrics to 330–400 day durations.
  3. Search ranking placed higher-ID GLEIF ETFs/trusts above exact `TICKER` / `public` company matches — fixed with deterministic ticker/corporate-name ranking.
  4. Unlayered `.input-field { w-full }` overrode Tailwind width utilities on the Activity Monitor filter bar — moved component classes into `@layer components`.

## 3. Chrome Visual & Console Verification (All 6 Global Routes)
Verified in Chrome `159.0.8154.113` via CDP (`1440×900`):
- `/global/discover`, `/global/companies/1`, `/global/activity`, `/global/compare`, `/global/watchlists`, `/global/providers` — all rendered cleanly
- Live header clock ticked (`17:19:22` → `17:19:24`) with `LIVE` SSE indicator
- Console errors: **`0`** · Uncaught exceptions: **`0`** · `favicon.ico` 404 fixed via inline SVG icon

## 4. Frontend TypeScript Check & Production Build
Result: **PASSED** (`tsc -b && vite build`, `0` TypeScript errors, `10.21s`)
- `dist/assets/index-aOLfQJT3.css` — `24.92 kB` (`4.91 kB` gzip)
- `dist/assets/index-CcURW533.js` — `846.54 kB` (`234.34 kB` gzip)

## 5. Honest Coverage & Provider Limitations
- **Free, Live & Verified (`200 OK`):** GLEIF Global LEI Registry, SEC EDGAR (`company_tickers.json`, `submissions`, `xbrl/companyfacts`), Wikidata Entity API.
- **Intermittent / Network-Dependent:** GDELT Doc 2.0 News API timed out during probing on this network; adapter handles timeouts gracefully with cached/unavailable state and never fabricates headlines.
- **API-Key-Gated (Adapters Registered, Not Active Without Keys):** UK Companies House (`COMPANIES_HOUSE_API_KEY`), OpenCorporates (`OPENCORPORATES_API_TOKEN`), Market Quotes (`FINNHUB_API_KEY` / `ALPHA_VANTAGE_API_KEY`).
- **Real-Time Honesty:** The visible UI clock & SSE heartbeat tick continuously; external filings/registries update according to each official provider's real publication schedule. Simulated demo events are strictly badged `SIMULATED DEMO` and never mixed with real records.
