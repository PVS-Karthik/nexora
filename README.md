# NEXORA v2.0 — Global Real-Time Company & AI Business Intelligence SaaS Platform

> Two tightly integrated intelligence suites inside one modular FastAPI + React/TypeScript SaaS platform:
> 1. **Internal BI Suite** — Upload business CSVs or load **Nexora Electronics** (18 months of consistent synthetic data), run an automated 7-stage pipeline across Consumer, Competitor, Predictive, Marketing, Financial & Decision AI, chat with your data, and export real ReportLab PDFs & 8 sanitized CSVs.
> 2. **Global Real-Time Company Intelligence** — Discover real public & private companies worldwide via **GLEIF LEI Registry**, **SEC EDGAR (10-K/10-Q/8-K filings & real XBRL financials)**, **Wikidata**, and resilient **GDELT News**; resolve entities by authoritative IDs only; stream live events over **Server-Sent Events (SSE)** with a 1-second clock & auto-reconnect; monitor Watchlists, Alert Rules & Provider Health; and strictly separate **Real Data** from **Simulated Demo Events**.

---

## Core Modules & Capabilities

| Module | What It Delivers |
|---|---|
| **Auth & Isolation** | Register, login, logout, password recovery hook, clearly labelled **Demo Login**, salted `scrypt` hashing + HS256 JWT, tenant-isolated workspaces, Supabase PostgreSQL RLS schema. |
| **Main Dashboard** | Total revenue, orders, AOV, gross margin, satisfaction index, MoM growth, category share, top products, alerts, recent analyses, interactive filters, real 7-stage progress bar. |
| **Dataset Management** | Multi-CSV upload (`.csv` only, 15 MB limit, binary check), quality score, missing/duplicate/numeric/date validation, preview table, auto column mapping + manual remap endpoint. |
| **Consumer Intelligence** | Text cleaning, negation-aware lexicon sentiment (**honest fallback disclosure**; optional Hugging Face hook), satisfaction index, sentiment trend, keyword extraction (`scikit-learn`), complaint & praise topics, product-level comparison. |
| **Competitor Intelligence** | Category price comparison, price-vs-rating scatter positioning, advantages/watchouts, manual competitor CRUD (zero unconsented scraping). |
| **Predictive BI** | Monthly trend detection, **Holt Linear Exponential Smoothing** (or moving-average baseline when history is short), 80% uncertainty band, real historical holdout **MAE/RMSE/MAPE** metrics, seasonality index (12+ mo), explicit limitations. |
| **Marketing Intelligence** | Spend, impressions, clicks, conversions, **CTR, CVR, CPC, CPA, ROAS**, channel comparison, monthly trend, top/bottom campaigns, channel filter. |
| **Financial Intelligence** | Revenue, COGS, gross profit/margin, OpEx, net profit estimate, break-even units/revenue, monthly P&L, product profitability, and **interactive what-if scenario simulator**. |
| **AI Decision Intelligence** | Cross-module evidence-grounded recommendations (`Critical` / `High` / `Medium` / `Low`) with supporting metrics, source dataset, suggested action, and estimated implication. |
| **BI Chat Assistant** | Grounded Q&A answering directly from calculated results with source & date-range citations — zero hallucinations, no external LLM key required. |
| **Automated Report Centre** | In-browser preview, **real ReportLab PDF download**, **8 sanitized CSV table exports**, and saved report history. |
| **Optional Market News** | GDELT public news integration with 6-hour SQLite cache and honest unavailable fallback (never fabricates headlines). |

---

## Technology Stack
- **Frontend:** React 18, Vite, TypeScript, Tailwind CSS, Recharts, Lucide React, React Router v6, Axios
- **Backend:** Python 3.12+, FastAPI, Pydantic v2, Pandas, NumPy, Scikit-learn, ReportLab, HTTPX, Pytest
- **Database & Auth:** Local SQLite (zero-setup dev/demo) + hosted **Supabase PostgreSQL + RLS** migration (`database/supabase_schema.sql`)
- **Deployment Ready:** `vercel.json` (frontend), `render.yaml` & `backend/Dockerfile` (backend), `docker-compose.yml` (local full-stack)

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

### 2. Frontend App (port `5173`)
```powershell
cd C:\Users\HP\nexora\frontend
npm install
npm run dev
```
Open **`http://localhost:5173`** and click **Try Demo Workspace (Nexora Electronics)**.

### 3. Run Automated Tests
```powershell
cd C:\Users\HP\nexora
.\backend\.venv\Scripts\pytest.exe tests\test_nexora_backend.py -v
```

### 4. Production Build / Docker
```powershell
cd C:\Users\HP\nexora\frontend
npm run build

# Or full-stack Docker Compose:
docker compose up --build
```

---

## Documentation
- Architecture, DB schema, API list, datasets & demo walkthrough: [`documentation/ARCHITECTURE.md`](documentation/ARCHITECTURE.md)
- Supabase PostgreSQL + RLS SQL: [`database/supabase_schema.sql`](database/supabase_schema.sql)
- Sample CSV generator: [`datasets/generate_sample_data.py`](datasets/generate_sample_data.py)

## Known Limitations
- **Demo Authentication:** Local mode uses SQLite + HS256 JWT without sending outbound recovery emails; set `SUPABASE_URL` & `SUPABASE_ANON_KEY` for hosted Supabase Auth.
- **Sentiment Fallback:** Runs transparent local lexicon + `scikit-learn` TF-IDF/keyword extraction by default (optional `USE_HF_SENTIMENT=true` hook when `transformers` is installed).
- **Financial & Forecast Estimates:** Outputs are statistical/management estimates derived strictly from uploaded or sample CSVs — not audited accounting advice or guaranteed future sales.
- **Live News:** GDELT public API may be rate-limited or offline depending on network access; NEXORA honestly shows an unavailable message rather than inventing headlines.

## License
MIT License — see [`LICENSE`](LICENSE).
