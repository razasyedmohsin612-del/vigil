"""VIGIL HTTP API. Serves the React Command Center SPA (or legacy static site fallback) from the same origin."""
from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, status
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.api.router import api_router
from app.core.config import FRONTEND_DIST_DIR, SITE_DIR
from app.core.database import init_db

log = logging.getLogger("vigil")


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    yield


app = FastAPI(
    title="VIGIL API",
    version="1.0.0",
    description="Insider threat and ransomware detection: rules, Isolation Forest, and analyst review.",
    lifespan=lifespan,
)

app.include_router(api_router)

if (FRONTEND_DIST_DIR / "index.html").exists():
    if (FRONTEND_DIST_DIR / "assets").exists():
        app.mount("/assets", StaticFiles(directory=FRONTEND_DIST_DIR / "assets"), name="assets")

    @app.get("/{full_path:path}", include_in_schema=False)
    def serve_spa(full_path: str):
        if full_path.startswith("api/"):
            raise HTTPException(status.HTTP_404_NOT_FOUND, "Not found")
        candidate = (FRONTEND_DIST_DIR / full_path).resolve()
        if candidate.is_file() and candidate.is_relative_to(FRONTEND_DIST_DIR.resolve()):
            return FileResponse(candidate)
        return FileResponse(FRONTEND_DIST_DIR / "index.html")
elif SITE_DIR.exists():
    app.mount("/", StaticFiles(directory=SITE_DIR, html=True), name="site")
