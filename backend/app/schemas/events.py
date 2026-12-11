"""Event ingestion Pydantic schemas."""
from __future__ import annotations

import datetime as dt
from typing import Literal

from pydantic import BaseModel, Field

EventType = Literal[
    "logon", "logoff", "device_connect", "file_access", "download",
    "external_transfer", "file_modify", "file_rename", "canary_hit",
    "file_create", "file_delete",
]

EventOrigin = Literal["simulated", "endpoint_agent"]


class EventIn(BaseModel):
    timestamp: dt.datetime
    user_id: str = Field(min_length=1, max_length=32)
    department: str = Field(default="", max_length=64)
    role: str = Field(default="", max_length=64)
    event_type: EventType
    device_id: str = Field(default="", max_length=64)
    resource: str = Field(default="", max_length=64)
    sensitivity: str = Field(default="", max_length=16)
    size_mb: float = Field(default=0.0, ge=0, le=1_000_000)
    file_ext: str = Field(default="", max_length=16)
    origin: EventOrigin = "simulated"
    external_event_id: str | None = Field(default=None, max_length=128)


class EventsIn(BaseModel):
    events: list[EventIn] = Field(min_length=1, max_length=5000)
