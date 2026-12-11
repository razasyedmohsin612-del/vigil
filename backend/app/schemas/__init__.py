"""Pydantic schema registry (preserves backward-compatible `from app.schemas import ...`)."""
from app.schemas.alerts import ReviewIn
from app.schemas.auth import (
    DeviceCreateIn,
    LoginIn,
    OrganizationUpdateIn,
    RoleType,
    UserCreateIn,
    UserOut,
    UserUpdateIn,
)
from app.schemas.events import EventIn, EventsIn, EventType
from app.schemas.website import ContactIn

__all__ = [
    "ContactIn",
    "DeviceCreateIn",
    "EventIn",
    "EventsIn",
    "EventType",
    "LoginIn",
    "OrganizationUpdateIn",
    "ReviewIn",
    "RoleType",
    "UserCreateIn",
    "UserOut",
    "UserUpdateIn",
]
