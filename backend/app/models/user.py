"""VIGIL authentication user domain model (distinct from monitored Subjects)."""
from __future__ import annotations

import datetime as dt

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.models.organization import _utc_now


class User(Base):
    """VIGIL platform login account (administrator, security_analyst, employee).

    Monitored identities (e.g., U001) belong in `subjects`, never in `users`.
    Passwords must only be stored as cryptographic hashes in `password_hash`.
    """
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    organization_id: Mapped[int] = mapped_column(ForeignKey("organizations.id"), index=True)
    email: Mapped[str] = mapped_column(String(254), unique=True, index=True, nullable=False)
    full_name: Mapped[str] = mapped_column(String(120), nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[str] = mapped_column(String(32), default="analyst", index=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[dt.datetime] = mapped_column(DateTime, default=_utc_now)
    updated_at: Mapped[dt.datetime] = mapped_column(DateTime, default=_utc_now)
