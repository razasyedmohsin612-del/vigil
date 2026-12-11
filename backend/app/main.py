"""VIGIL HTTP API. Serves the public website and the analyst dashboard from the same origin."""
from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app.api.router import api_router
from app.core.config import ADMIN_KEY, SITE_DIR
from app.core.database import init_db

log = logging.getLogger("vigil")


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    if not ADMIN_KEY:
        log.warning("VIGIL_ADMIN_KEY is not set: admin endpoints are open. Set it before deploying.")
    yield


app = FastAPI(
    title="VIGIL API",
    version="1.0.0",
    description="Insider threat and ransomware detection: rules, Isolation Forest, and analyst review.",
    lifespan=lifespan,
)

app.include_router(api_router)

if SITE_DIR.exists():
    app.mount("/", StaticFiles(directory=SITE_DIR, html=True), name="site")
