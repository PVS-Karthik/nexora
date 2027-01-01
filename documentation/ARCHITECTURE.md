# NEXORA — Architecture, Schema, API, Datasets & Walkthrough

## System Architecture

```mermaid
flowchart LR
  UI["React 18 + Vite + TS<br/>Tailwind + Recharts + Lucide"] -->|"Axios + Bearer JWT"| API["FastAPI Backend<br/>8 Modular Routers"]
  API --> Val["CSV Validation &<br/>Auto Column Mapping"]
  API --> Pipe["7-Stage Analysis Pipeline"]
  Pipe --> C["Consumer NLP<br/>(Lexicon + TF-IDF / HF hook)"]
  Pipe --> Comp["Competitor Positioning"]
  Pipe --> Pred["Predictive BI<br/>(Holt Linear + Holdout Metrics)"]
  Pipe --> Mkt["Marketing ROAS Engine"]
  Pipe --> Fin["Financial P&L & Scenario Sim"]
  Pipe --> Dec["Decision Intelligence<br/>(Evidence Rules Engine)"]
  API --> Chat["Grounded BI Chat Assistant"]
  API --> Rep["ReportLab PDF + CSV Exports"]
  API --> DB[("SQLite (Dev/Demo)<br/>Supabase PostgreSQL + RLS (Prod)")]
  API -.->|"Optional w/ cache + fallback"| News["GDELT Public News API"]
```

## Database Schema
- Full PostgreSQL + Row-Level Security schema: [`database/supabase_schema.sql`](../database/supabase_schema.sql).
- Local zero-setup development mirror: `backend/app/db.py` (SQLite with WAL + foreign keys + strict `user_id` isolation).
- Tables: `users`, `user_preferences`, `businesses`, `datasets`, `competitors`, `analysis_runs`, `recommendations`, `saved_reports`, `news_cache`.

## API Documentation
Live interactive Swagger UI: `http://127.0.0.1:8000/docs`
- `GET /api/health`
- `POST /api/auth/register`, `/login`, `/demo`, `/recover`, `GET /api/auth/me`, `PUT /api/auth/preferences`
- `GET/POST /api/businesses`, `DELETE /api/businesses/{id}`, `POST /api/businesses/load-demo-workspace?run_analysis=true`
- `GET /api/datasets/schemas`, `GET /api/datasets`, `POST /api/datasets/upload`, `PUT /api/datasets/{id}/mapping`, `DELETE /api/datasets/{id}`
- `POST /api/analysis/run`, `GET /api/analysis/latest`, `GET /api/analysis/history`, `GET /api/analysis/status/{id}`, `POST /api/analysis/financial/scenario`
- `GET/POST /api/competitors`, `DELETE /api/competitors/{id}`
- `POST /api/chat`
- `GET /api/news`
- `GET/POST /api/reports`, `GET /api/reports/pdf/{run_id}`, `GET /api/reports/csv/{run_id}/{table_name}`

## Sample Dataset Documentation (`datasets/` — Nexora Electronics)
Generated deterministically via `datasets/generate_sample_data.py` (`seed=42`), covering **Jul 2025 – Dec 2026 (18 months)**:
- `products.csv` (12 SKUs across Smartphones, Laptops, Audio, Wearables, Accessories)
- `customers.csv` (320 synthetic identities)
- `sales_transactions.csv` (3,290 orders with Indian festive seasonality)
- `customer_reviews.csv` (680 reviews aligned with SKU quality stories — e.g., **Edge Air Phone** overheating/charger issues & declining sales!)
- `competitors.csv` (10 sample competitor products — clearly labelled demonstration data)
- `marketing_campaigns.csv` (108 monthly channel records — Email CRM high ROAS vs **Programmatic Display** underperforming `<1.0x`)
- `business_expenses.csv` (90 monthly OpEx rows across 5 categories)

## Demo Walkthrough
1. Start backend & frontend (see `README.md`).
2. Click **Try Demo Workspace (Nexora Electronics)** on `/login`.
3. Click **Load Demo & Run Full Analysis** on the Dashboard (executes the real 7-stage pipeline).
4. Explore **Consumer BI**, **Competitors**, **Predictive** (adjust horizon), **Marketing** (filter channels), **Financial** (move what-if sliders!), **Decision AI**, **BI Assistant** (ask *"Why did revenue decline?"*), and **Reports** (download real PDF + CSVs).
