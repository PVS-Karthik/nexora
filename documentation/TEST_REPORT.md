# NEXORA v2.0 — Automated Test & Live Verification Report

Date: 2027-01-01  
Environment: Windows · Python 3.14.10 · Node.js v24.22.3

## 1. Automated Pytest Suite (`pytest tests/ -v`)
Result: **9 / 9 PASSED** (`12.26s`)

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

## 2. Frontend TypeScript Check & Production Build
Result: **PASSED** (`tsc -b && vite build`, `0` TypeScript errors, `10.42s`)
- `dist/assets/index-CKB7cSNt.css` — `24.92 kB` (`4.87 kB` gzip)
- `dist/assets/index-e56fGvfi.js` — `846.08 kB` (`234.26 kB` gzip)

## 3. Honest Coverage & Provider Limitations
- **Free, Live & Verified (`200 OK`):** GLEIF Global LEI Registry, SEC EDGAR (`company_tickers.json`, `submissions`, `xbrl/companyfacts`), Wikidata Entity API.
- **Intermittent / Network-Dependent:** GDELT Doc 2.0 News API timed out during probing on this network; adapter handles timeouts gracefully with cached/unavailable state and never fabricates headlines.
- **API-Key-Gated (Adapters Registered, Not Active Without Keys):** UK Companies House (`COMPANIES_HOUSE_API_KEY`), OpenCorporates (`OPENCORPORATES_API_TOKEN`), Market Quotes (`FINNHUB_API_KEY` / `ALPHA_VANTAGE_API_KEY`).
- **Real-Time Honesty:** The visible UI clock & SSE heartbeat tick continuously; external filings/registries update according to each official provider's real publication schedule. Simulated demo events are strictly badged `SIMULATED DEMO` and never mixed with real records.
