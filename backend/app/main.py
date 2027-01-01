"""NEXORA Business Intelligence Platform — FastAPI Application Entrypoint."""
from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .auth import ensure_demo_user
from .config import CORS_ORIGINS, USE_SUPABASE
from .db import init_db
from .routers import analysis, auth, businesses, chat, competitors, datasets, news, reports

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    ensure_demo_user()
    yield


app = FastAPI(
    title="NEXORA Business Intelligence API",
    version="1.0.0",
    description="Modular AI-powered Business Intelligence SaaS API with automated analytics, NLP sentiment, statistical forecasting, financial modeling, and PDF/CSV reporting.",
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
        "version": "1.0.0",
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
