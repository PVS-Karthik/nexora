# NEXORA v2.0 — Global Real-Time Company & AI Business Intelligence SaaS Platform

[![Live on Vercel](https://img.shields.io/badge/Vercel-Live%20Full--Stack-000000?logo=vercel)](https://nexora-xi-gray.vercel.app)
[![GitHub Pages](https://img.shields.io/badge/GitHub%20Pages-Live%20Demo-2563eb?logo=github)](https://pvs-karthik.github.io/nexora/)
[![API Health](https://img.shields.io/badge/FastAPI-v2.0.0-059669?logo=fastapi)](https://nexora-xi-gray.vercel.app/api/health)

**Live Full-Stack (Vercel — Vite + FastAPI):** [`https://nexora-xi-gray.vercel.app`](https://nexora-xi-gray.vercel.app)  
**Live GitHub Pages Mirror (connected to Vercel API):** [`https://pvs-karthik.github.io/nexora/`](https://pvs-karthik.github.io/nexora/)  
**API Health Check:** [`https://nexora-xi-gray.vercel.app/api/health`](https://nexora-xi-gray.vercel.app/api/health)

> Two integrated intelligence suites in one modular FastAPI + React/TypeScript SaaS platform:
> 1. **Global Real-Time Company Intelligence (`REAL PUBLIC DATA`)** — **112 real multinational corporations** across **16 countries** pulled live from **SEC EDGAR** (`1,620` official filings, `1,238` audited annual XBRL observations) and **GLEIF Global LEI Registry** (`193` verified identifiers), plus **Wikidata** enrichment and resilient **GDELT News**; deterministic entity resolution; **Server-Sent Events (SSE)** live stream with 1-second clock & auto-reconnect; Watchlists, Alert Rules & Provider Health; and strict **Real vs. Simulated Demo** separation.
> 2. **Internal AI BI Suite (`DEMO DATA` / Upload Your CSVs)** — Load **Nexora Electronics** (18 months of consistent synthetic CSVs) or upload custom business datasets, run a real **7-stage automated pipeline** across Consumer, Competitor, Predictive, Marketing, Financial & Decision AI, chat with grounded answers, and export **ReportLab PDFs** & **8 sanitized CSVs**.

---

## Application Screenshots

### Global Real-Time Company Intelligence (`REAL PUBLIC DATA`)

| Global Discovery — 112 Real MNCs (16 Countries) | Company Profile — Apple Inc. (FY2021–FY2026 XBRL) |
|---|---|
| ![Global Discovery 112 MNCs](documentation/screenshots/global-discovery-112-mncs.png) | ![Apple Inc XBRL Profile](documentation/screenshots/company-profile-apple-xbrl.png) |

| Live Activity — Official SEC Filings Stream | Side-by-Side Comparison (Amazon · Apple · Microsoft · NVIDIA) |
|---|---|
| ![Live Activity SEC Filings](documentation/screenshots/live-activity-sec-filings.png) | ![Compare Global MNCs](documentation/screenshots/compare-global-mncs.png) |

![Data-Source Health & Provider Monitor](documentation/screenshots/provider-health-monitor.png)

### Internal AI BI Suite

| Executive Overview Dashboard | Competitor Intelligence Positioning |
|---|---|
| ![BI Overview Dashboard](documentation/screenshots/bi-overview-dashboard.png) | ![BI Competitor Intelligence](documentation/screenshots/bi-competitor-intelligence.png) |

| Predictive Forecasting (Holt Smoothing + Uncertainty Band) | Financial P&L & What-If Scenario Simulator |
|---|---|
| ![BI Predictive Forecast](documentation/screenshots/bi-predictive-forecast.png) | ![BI Financial Simulator](documentation/screenshots/bi-financial-simulator.png) |

---

## Core Modules & Capabilities

| Module | What It Delivers |
|---|---|
| **Global Company Discovery** | Search & filter **112+ real MNCs** across **US (`51`), India (`26`), UK (`7`), Germany (`6`), Japan (`4`), China (`3`), South Korea (`3`), Switzerland (`2`), France (`2`), Netherlands (`2`), Brazil, Denmark, Ireland, Sweden, Taiwan & Uruguay** via live **SEC EDGAR**, **GLEIF**, and **Wikidata** APIs, with one-click **Sync Top Global MNCs**. |
| **Company Intelligence Profile** | Field-level freshness strip, verified `CIK`/`TICKER`/`LEI` identifiers, aliases, deterministic evidence-linked summary + SWOT + risk level, audited annual XBRL revenue chart (`FY2021`–`FY2026`, 330–400 day FY duration filter across ASC 606 tags), official filings & provenance trail. |
| **Real-Time Activity Monitor** | Live **Server-Sent Events (`/api/global/stream`)** stream with 1-second ticking clock, heartbeat, auto-reconnect backoff, idempotent deduplication, country/category/importance filters, and explicit **`REAL · sec_edgar`** vs **`SIMULATED DEMO`** badges. |
| **Global Comparison** | Side-by-side comparison of 2–4 real MNCs covering entity type, country, risk level, latest SEC revenue, filings count, sentiment, and data mode. |
| **Watchlists, Alerts & Notifications** | Follow companies, create custom watchlists and event alert rules, receive real-time unread bell notifications, and mark-all-read. |
| **Data-Source Health Monitor** | Inspect, test, enable, or disable all **7 registered providers** (`gleif`, `sec_edgar`, `wikidata`, `gdelt`, plus API-key-gated `companies_house`, `opencorporates`, `market_data`) with real request/error counts and timestamps. |
| **Auth & Isolation** | Register, login, logout, clearly labelled **Demo Login**, salted `scrypt` hashing + HS256 JWT, tenant-isolated workspaces, Supabase PostgreSQL RLS schema. |
| **Main BI Dashboard & Datasets** | Revenue, orders, AOV, gross margin, satisfaction, growth, top products/categories, alerts, multi-CSV upload (15 MB limit, quality score, manual column remap), real 7-stage progress bar. |
| **Consumer, Competitor & Predictive BI** | Negation-aware lexicon sentiment + `scikit-learn` keywords, competitor price-vs-rating scatter & CRUD, Holt Linear Exponential Smoothing with 80% confidence band & real holdout **MAE/RMSE/MAPE**. |
| **Marketing & Financial Intelligence** | CTR/CVR/CPC/CPA/ROAS, campaign & channel filters, P&L, gross/net margins, break-even calculator, and interactive what-if scenario simulator. |
| **AI Decision Engine, BI Chat & Reports** | Evidence-grounded recommendations, cited Q&A assistant, in-browser 11-section report preview, **ReportLab PDF download**, and **8 sanitized CSV exports**. |

---

## Technology Stack
- **Frontend:** React 18, Vite 6, TypeScript, Tailwind CSS, Recharts, Lucide React, React Router v6, Axios
- **Backend:** Python 3.12+ (tested on `3.14.10`), FastAPI, Pydantic v2, Pandas, NumPy, Scikit-learn, ReportLab, HTTPX, Pytest
- **Database & Auth:** Local SQLite (`WAL` + `busy_timeout`, zero-setup dev/demo) + hosted **Supabase PostgreSQL + RLS** migration (`database/supabase_schema.sql`)
- **Deployment Ready:** `vercel.json` (frontend), `render.yaml` & `backend/Dockerfile` (backend, dynamic `$PORT`), `docker-compose.yml` (local full-stack)

---

## Quickstart (Local)

### 1. Backend API (port `8000`)
```powershell
cd C:\Users\HP\nexora\backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\uvicorn.exe app.main:app --reload --port 8000
```
- Swagger API Docs: `http://127.0.0.1:8000/docs`
- Health check: `http://127.0.0.1:8000/api/health`
- Optional CLI MNC seed: `.\.venv\Scripts\python.exe -c "from app.global_intel.seed_mncs import seed_global_mncs; print(seed_global_mncs())"` (or click **Sync Top Global MNCs** in the UI)

### 2. Frontend App (port `5173`)
```powershell
cd C:\Users\HP\nexora\frontend
npm install
npm run dev
```
Open **`http://localhost:5173`**, click **Try Demo Workspace (Nexora Electronics)**, and explore both **Internal BI Suite** and **Global Real-Time Intel**.

### 3. Run Automated Tests & Build
```powershell
cd C:\Users\HP\nexora
.\backend\.venv\Scripts\pytest.exe tests/ -v
cd frontend
npm run build
```
Latest verified results (see [`documentation/TEST_REPORT.md`](documentation/TEST_REPORT.md)):
- **Pytest:** `9 / 9 passed` (`15.50s`)
- **Frontend build:** `tsc -b && vite build` passed (`0` TypeScript errors, `10.38s`)
- **Chrome visual audit:** `0` console errors, `0` exceptions, `0` failed/404 network requests

---

## Deployment Guide

### Backend on Render
1. Push this repo to GitHub.
2. Create a new **Web Service** on Render pointing to the repo — `render.yaml` automatically configures `backend/Dockerfile`, `/api/health`, `JWT_SECRET`, and `NEXORA_DATA_DIR=/tmp/nexora_data`.
3. Set `CORS_ORIGINS` to your Vercel frontend URL (e.g. `https://nexora.vercel.app`).
4. Optional API keys: `FINNHUB_API_KEY`, `ALPHA_VANTAGE_API_KEY`, `COMPANIES_HOUSE_API_KEY`, `OPENCORPORATES_API_TOKEN`, `OPENAI_API_KEY`.

### Frontend on Vercel
1. Import the same GitHub repo in Vercel (`vercel.json` builds `frontend/` → `frontend/dist` with SPA rewrites).
2. Add environment variable `VITE_API_URL=https://<your-render-service>.onrender.com`.
3. Redeploy and verify `/global/discover` → click **Sync Top Global MNCs**.

### Database on Supabase (Optional)
Run [`database/supabase_schema.sql`](database/supabase_schema.sql) in the Supabase SQL Editor and set `SUPABASE_URL` & `SUPABASE_ANON_KEY` in the backend environment.

---

## Documentation
- Architecture & API overview: [`documentation/ARCHITECTURE.md`](documentation/ARCHITECTURE.md)
- Automated & live verification report: [`documentation/TEST_REPORT.md`](documentation/TEST_REPORT.md)
- Supabase PostgreSQL + RLS SQL: [`database/supabase_schema.sql`](database/supabase_schema.sql)
- Sample CSV generator: [`datasets/generate_sample_data.py`](datasets/generate_sample_data.py)

## Honest Coverage & Known Limitations
- **Free, Live & Verified (`200 OK`):** **GLEIF Global LEI Registry**, **SEC EDGAR** (`company_tickers.json`, `submissions`, `xbrl/companyfacts`), and **Wikidata Entity API**.
- **Foreign Issuers (`20-F` / `6-K`):** Non-US MNCs file under IFRS/local GAAP rather than US-GAAP `10-K` USD tags, so NEXORA displays their real filings/LEIs without inventing USD revenue numbers.
- **Network-Limited News:** GDELT Doc 2.0 returned `ConnectTimeout` on the dev network; the UI transparently shows `Unavailable` / `No news fabricated`.
- **API-Key-Gated Providers:** `Companies House`, `OpenCorporates`, and `Market Quotes` (`Finnhub`/`Alpha Vantage`) are registered adapters that stay inactive until keys are provided.
- **Demo Mode & Estimates:** Internal BI Suite demo datasets are synthetic (`Nexora Electronics`); live global demo events are strictly badged `SIMULATED DEMO` and never mixed with real provider records.

## License
MIT License — see [`LICENSE`](LICENSE).
