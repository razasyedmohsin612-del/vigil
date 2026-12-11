"""Alert review Pydantic schemas."""
from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class ReviewIn(BaseModel):
    decision: Literal["approved", "dismissed", "escalated"]
    analyst: str = Field(min_length=1, max_length=80)
    notes: str = Field(default="", max_length=1000)
