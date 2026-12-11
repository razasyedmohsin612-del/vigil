from __future__ import annotations

import datetime as dt
from typing import Literal

from pydantic import BaseModel, EmailStr, Field

EventType = Literal[
    "logon", "logoff", "device_connect", "file_access", "download",
    "external_transfer", "file_modify", "file_rename", "canary_hit",
]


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


class EventsIn(BaseModel):
    events: list[EventIn] = Field(min_length=1, max_length=5000)


class ReviewIn(BaseModel):
    decision: Literal["approved", "dismissed", "escalated"]
    analyst: str = Field(min_length=1, max_length=80)
    notes: str = Field(default="", max_length=1000)


class ContactIn(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    email: EmailStr
    company: str = Field(default="", max_length=120)
    subject: str = Field(default="", max_length=160)
    message: str = Field(min_length=10, max_length=2000)
