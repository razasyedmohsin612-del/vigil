"""Central configuration. Override values with environment variables."""
from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent.parent  # backend/
load_dotenv(BASE_DIR / ".env", override=False)
PROJECT_DIR = BASE_DIR.parent                             # VIGIL project root
DATA_DIR = BASE_DIR / "data"
MODEL_DIR = BASE_DIR / "models"
FRONTEND_DIST_DIR = PROJECT_DIR / "frontend" / "dist"  # React production build
SITE_DIR = PROJECT_DIR / "site"                           # legacy static fallback


def normalize_database_url(raw: str) -> str:
    """Normalize PostgreSQL URLs to use the psycopg 3 SQLAlchemy dialect."""
    if raw.startswith("postgres://"):
        return "postgresql+psycopg://" + raw[len("postgres://"):]
    if raw.startswith("postgresql://"):
        return "postgresql+psycopg://" + raw[len("postgresql://"):]
    return raw


def resolve_database_url() -> str:
    """Resolve database URL from DATABASE_URL or legacy VIGIL_DB_URL, defaulting to local SQLite."""
    raw = (
        os.getenv("DATABASE_URL")
        or os.getenv("VIGIL_DB_URL")
        or f"sqlite:///{BASE_DIR / 'vigil.db'}"
    )
    return normalize_database_url(raw)


DATABASE_URL = resolve_database_url()
DB_URL = DATABASE_URL  # Backward-compatible alias

ADMIN_KEY = os.getenv("VIGIL_ADMIN_KEY", "")              # empty = open (dev only)
SESSION_COOKIE_NAME = "vigil_session"
SESSION_TTL_MINUTES = int(os.getenv("VIGIL_SESSION_TTL_MINUTES", "480"))
COOKIE_SECURE = os.getenv("VIGIL_COOKIE_SECURE", "false").lower() in {"1", "true", "yes"}
CORS_ORIGINS = [o.strip() for o in os.getenv("VIGIL_CORS_ORIGINS", "").split(",") if o.strip()]

# OpenAI Copilot (optional; core detection never depends on OpenAI)
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "").strip()
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini").strip()
OPENAI_MAX_INPUT_CHARS = int(os.getenv("OPENAI_MAX_INPUT_CHARS", "6000"))
OPENAI_MAX_OUTPUT_TOKENS = int(os.getenv("OPENAI_MAX_OUTPUT_TOKENS", "600"))
OPENAI_TIMEOUT_SECONDS = float(os.getenv("OPENAI_TIMEOUT_SECONDS", "20.0"))

# Contact Us Email Notifications (Resend API)
RESEND_API_KEY = os.getenv("RESEND_API_KEY", "").strip()
CONTACT_NOTIFICATION_EMAIL = os.getenv("CONTACT_NOTIFICATION_EMAIL", "mohsin32006@gmail.com").strip()
EMAIL_FROM = os.getenv("EMAIL_FROM", "").strip()
RESEND_TIMEOUT_SECONDS = float(os.getenv("RESEND_TIMEOUT_SECONDS", "10.0"))

EVENTS_CSV = DATA_DIR / "vigil_events.csv"
LABELS_CSV = DATA_DIR / "vigil_labels.csv"                # evaluation only
MODEL_PATH = MODEL_DIR / "isolation_forest.joblib"
EVALUATION_PATH = MODEL_DIR / "evaluation.json"

# Scoring
ALERT_THRESHOLD = 60            # risk score at which an alert is raised
ML_WEIGHT = 45                  # max points the ML layer can add (never alerts alone)
MIN_BASELINE_DAYS = 5           # prior days needed before z-score rules apply
AFTER_HOURS_START = 7           # logons before this hour are after-hours
AFTER_HOURS_END = 20            # logons at/after this hour are after-hours
BULK_DOWNLOAD_MB = 500          # absolute bulk-download trigger (MB per day)
EXTERNAL_TRANSFER_MB = 50       # external transfer trigger (MB per day)
ZSCORE_ALERT = 3.0              # deviation from personal baseline (std devs)

# Policy: departments allowed to read sensitive resources
SENSITIVE_AUTHORIZED_DEPTS = {"Finance", "HR", "IT and Security"}
SUSPICIOUS_EXTENSIONS = {".locked", ".encrypted", ".crypt", ".enc", ".ryk"}
