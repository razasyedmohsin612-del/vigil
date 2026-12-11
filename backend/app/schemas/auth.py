"""Authentication, user provisioning, organization, and device schemas."""
from __future__ import annotations

import datetime as dt
from typing import Literal

from pydantic import BaseModel, EmailStr, Field

RoleType = Literal["administrator", "security_analyst", "employee"]


class LoginIn(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=256)


class UserOut(BaseModel):
    id: int
    organization_id: int
    subject_id: int | None
    email: str
    full_name: str
    role: str
    is_active: bool
    created_at: dt.datetime


class UserCreateIn(BaseModel):
    email: EmailStr
    full_name: str = Field(min_length=2, max_length=120)
    password: str = Field(min_length=12, max_length=256)
    role: RoleType
    subject_id: int | None = None


class UserUpdateIn(BaseModel):
    role: RoleType | None = None
    is_active: bool | None = None
    full_name: str | None = Field(default=None, min_length=2, max_length=120)
    subject_id: int | None = None


class OrganizationUpdateIn(BaseModel):
    name: str = Field(min_length=2, max_length=120)


class DeviceCreateIn(BaseModel):
    device_key: str = Field(min_length=2, max_length=64)
    hostname: str = Field(default="", max_length=120)
    os_name: str = Field(default="", max_length=64)
    os_version: str = Field(default="", max_length=64)
    subject_id: int | None = None
