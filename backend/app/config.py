"""Central configuration for the NEXORA FastAPI backend."""
from __future__ import annotations

import hashlib
import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent.parent
PROJECT_ROOT = BASE_DIR.parent
DATASETS_DIR = (PROJECT_ROOT / "datasets") if (PROJECT_ROOT / "datasets").exists() else (BASE_DIR / "datasets")
_DEFAULT_DATA_DIR = "/tmp/nexora_data" if os.getenv("VERCEL") else str(BASE_DIR / "data")
DATA_DIR = Path(os.getenv("NEXORA_DATA_DIR", _DEFAULT_DATA_DIR))
UPLOAD_DIR = DATA_DIR / "uploads"
DB_PATH = Path(os.getenv("NEXORA_DB_PATH", str(DATA_DIR / "nexora.sqlite")))

DATA_DIR.mkdir(parents=True, exist_ok=True)
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

JWT_SECRET = os.getenv(
    "JWT_SECRET",
    hashlib.sha256(b"nexora-dev-secret-change-in-production").hexdigest(),
)
JWT_TTL_SECONDS = int(os.getenv("JWT_TTL_SECONDS", str(60 * 60 * 24 * 7)))

CORS_ORIGINS = [
    o.strip()
    for o in os.getenv(
        "CORS_ORIGINS",
        "http://localhost:5173,http://127.0.0.1:5173,http://localhost:3000,https://pvs-karthik.github.io",
    ).split(",")
    if o.strip()
]

MAX_UPLOAD_BYTES = int(os.getenv("MAX_UPLOAD_BYTES", str(15 * 1024 * 1024)))  # 15 MB

SUPABASE_URL = os.getenv("SUPABASE_URL", "").strip()
SUPABASE_ANON_KEY = os.getenv("SUPABASE_ANON_KEY", "").strip()
USE_SUPABASE = bool(SUPABASE_URL and SUPABASE_ANON_KEY)

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "").strip()
USE_HF_SENTIMENT = os.getenv("USE_HF_SENTIMENT", "false").lower() == "true"

DEMO_EMAIL = "demo@nexora.ai"
DEMO_PASSWORD = os.getenv("NEXORA_DEMO_PASSWORD", "NexoraDemo@2027")
DEMO_NAME = "Nexora Demo Analyst"
