"""Backward-compatible wrapper for app.core.database."""
from app.core.database import Base, SessionLocal, build_engine, engine, get_db, init_db

__all__ = ["Base", "SessionLocal", "build_engine", "engine", "get_db", "init_db"]
