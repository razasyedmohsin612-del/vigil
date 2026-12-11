"""Incident management, alert-to-incident correlation, and investigation note models."""
from __future__ import annotations

import datetime as dt

from sqlalchemy import DateTime, Float, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.models.organization import _utc_now


class Incident(Base):
    """Security incident aggregating correlated alerts, events, notes, and containment."""
    __tablename__ = "incidents"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    incident_key: Mapped[str] = mapped_column(String(32), unique=True, index=True, nullable=False)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str] = mapped_column(Text, default="")
    severity: Mapped[str] = mapped_column(String(16), default="medium", index=True)
    status: Mapped[str] = mapped_column(String(24), default="new", index=True)
    category: Mapped[str] = mapped_column(String(64), default="insider_threat", index=True)
    detection_source: Mapped[str] = mapped_column(String(64), default="insider_threat")
    subject_key: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    device_key: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    correlation_key: Mapped[str | None] = mapped_column(String(128), unique=True, nullable=True, index=True)
    assigned_to: Mapped[str | None] = mapped_column(String(254), nullable=True, index=True)
    resolution_summary: Mapped[str] = mapped_column(Text, default="")
    created_by: Mapped[str] = mapped_column(String(254), default="")
    created_at: Mapped[dt.datetime] = mapped_column(DateTime, default=_utc_now, index=True)
    updated_at: Mapped[dt.datetime] = mapped_column(DateTime, default=_utc_now)
    closed_at: Mapped[dt.datetime | None] = mapped_column(DateTime, nullable=True)


class IncidentAlert(Base):
    """Association between an Incident and an Alert with explainable correlation metadata."""
    __tablename__ = "incident_alerts"
    __table_args__ = (UniqueConstraint("incident_id", "alert_id", name="uq_incident_alert"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    incident_id: Mapped[int] = mapped_column(ForeignKey("incidents.id", ondelete="CASCADE"), index=True)
    alert_id: Mapped[int] = mapped_column(ForeignKey("alerts.id", ondelete="CASCADE"), index=True)
    correlation_reason: Mapped[str] = mapped_column(Text, default="")
    confidence: Mapped[float] = mapped_column(Float, default=1.0)
    link_status: Mapped[str] = mapped_column(String(24), default="confirmed", index=True)
    linked_by: Mapped[str] = mapped_column(String(254), default="")
    linked_at: Mapped[dt.datetime] = mapped_column(DateTime, default=_utc_now)


class InvestigationNote(Base):
    """Chronological analyst note, finding, evidence, or decision attached to an Incident."""
    __tablename__ = "investigation_notes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    incident_id: Mapped[int] = mapped_column(ForeignKey("incidents.id", ondelete="CASCADE"), index=True)
    author: Mapped[str] = mapped_column(String(254), nullable=False)
    note_type: Mapped[str] = mapped_column(String(32), default="note", index=True)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[dt.datetime] = mapped_column(DateTime, default=_utc_now, index=True)
