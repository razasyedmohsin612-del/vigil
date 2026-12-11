"""Alert review Pydantic schemas."""
from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class ReviewIn(BaseModel):
    decision: Literal["approved", "dismissed", "escalated"]
    # Optional legacy field; ignored on the backend where actor is derived from session.
    analyst: str | None = Field(default=None, max_length=80)
    notes: str = Field(default="", max_length=1000)
