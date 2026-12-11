"""Security Event domain model.

Preserves the existing `events` table schema for backward compatibility with
historical SQLite records and the insider-threat pipeline.

Future migrations will add explicit provenance (`origin`: `simulated` vs
`endpoint_agent`) and idempotency identifiers (`external_event_id`).
"""
from __future__ import annotations

import datetime as dt

from sqlalchemy import DateTime, Float, Index, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class Event(Base):
    """One raw activity record. Append-only."""
    __tablename__ = "events"
    __table_args__ = (Index("ix_events_user_ts", "user_id", "timestamp"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    timestamp: Mapped[dt.datetime] = mapped_column(DateTime, index=True)
    user_id: Mapped[str] = mapped_column(String(32), index=True)
    department: Mapped[str] = mapped_column(String(64), default="")
    role: Mapped[str] = mapped_column(String(64), default="")
    event_type: Mapped[str] = mapped_column(String(32), index=True)
    device_id: Mapped[str] = mapped_column(String(64), default="")
    resource: Mapped[str] = mapped_column(String(64), default="")
    sensitivity: Mapped[str] = mapped_column(String(16), default="")
    size_mb: Mapped[float] = mapped_column(Float, default=0.0)
    file_ext: Mapped[str] = mapped_column(String(16), default="")
