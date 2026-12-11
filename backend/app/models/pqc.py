"""Post-Quantum Cryptography (ML-KEM-768 and ML-DSA-65) key and operation models."""
from __future__ import annotations

import datetime as dt

from sqlalchemy import DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.models.organization import _utc_now


class PQCKey(Base):
    """PQC keypair metadata. Private key material is stored server-side only and never returned by APIs."""
    __tablename__ = "pqc_keys"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    organization_id: Mapped[int] = mapped_column(ForeignKey("organizations.id"), index=True)
    algorithm: Mapped[str] = mapped_column(String(32), index=True, nullable=False)
    label: Mapped[str] = mapped_column(String(120), nullable=False)
    public_key_b64: Mapped[str] = mapped_column(Text, nullable=False)
    private_key_b64: Mapped[str] = mapped_column(Text, nullable=False)
    fingerprint: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    created_by: Mapped[str] = mapped_column(String(254), nullable=False)
    created_at: Mapped[dt.datetime] = mapped_column(DateTime, default=_utc_now)


class PQCOperation(Base):
    """Recorded PQC demonstration operation (encapsulate/decapsulate or sign/verify)."""
    __tablename__ = "pqc_operations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    key_id: Mapped[int] = mapped_column(ForeignKey("pqc_keys.id", ondelete="CASCADE"), index=True)
    algorithm: Mapped[str] = mapped_column(String(32), nullable=False)
    operation: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    status: Mapped[str] = mapped_column(String(32), default="success")
    summary: Mapped[str] = mapped_column(Text, default="")
    actor: Mapped[str] = mapped_column(String(254), nullable=False)
    created_at: Mapped[dt.datetime] = mapped_column(DateTime, default=_utc_now, index=True)
