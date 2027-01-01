"""NEXORA Business Intelligence Platform — FastAPI Application Entrypoint."""
from __future__ import annotations

import asyncio
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .auth import ensure_demo_user
from .config import CORS_ORIGINS, USE_SUPABASE
from .db import init_db
from .global_intel.events import set_event_loop
from .global_intel.providers import seed_providers
from .global_intel.schema import init_global_tables
from .global_intel.seed_mncs import load_snapshot_if_empty
from .routers import analysis, auth, businesses, chat, competitors, datasets, global_intel, news, reports

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    init_global_tables()
    seed_providers()
    load_snapshot_if_empty()
    ensure_demo_user()
    set_event_loop(asyncio.get_running_loop())
    yield


app = FastAPI(
    title="NEXORA Global Company & Business Intelligence API",
    version="2.0.0",
    description="Modular AI-powered Business Intelligence & Global Real-Time Company Discovery SaaS API (GLEIF, SEC EDGAR, Wikidata, GDELT, SSE live events, NLP sentiment, forecasting, financial modeling & PDF/CSV reporting).",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health", tags=["system"])
def health():
    return {
        "status": "ok",
        "service": "nexora-api",
        "version": "2.0.0",
        "database_mode": "supabase-postgresql" if USE_SUPABASE else "local-sqlite-demo",
    }


app.include_router(auth.router)
app.include_router(businesses.router)
app.include_router(datasets.router)
app.include_router(analysis.router)
app.include_router(competitors.router)
app.include_router(chat.router)
app.include_router(news.router)
app.include_router(reports.router)
app.include_router(global_intel.router)
