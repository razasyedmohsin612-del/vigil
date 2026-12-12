"""Website contact Pydantic schemas."""
from __future__ import annotations

from pydantic import BaseModel, EmailStr, Field


class ContactIn(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    email: EmailStr
    company: str = Field(default="", max_length=120)
    subject: str = Field(default="", max_length=160)
    message: str = Field(min_length=10, max_length=2000)
    website: str = Field(default="", max_length=120)  # Honeypot field


class ContactReadUpdate(BaseModel):
    is_read: bool
