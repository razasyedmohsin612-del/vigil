"""ORM model registry.

Importing `app.models` registers all SQLAlchemy models with `Base.metadata`
and preserves backward-compatible imports such as `from app.models import Alert, Event`.
"""
from app.models.alert import Alert, UserDay
from app.models.audit import AuditLog, ContactMessage
from app.models.device import Device, EndpointAgent
from app.models.event import Event
from app.models.organization import Organization, _utc_now
from app.models.subject import Subject
from app.models.user import User, UserSession

_now = _utc_now

__all__ = [
    "Alert",
    "AuditLog",
    "ContactMessage",
    "Device",
    "EndpointAgent",
    "Event",
    "Organization",
    "Subject",
    "User",
    "UserDay",
    "UserSession",
    "_now",
]
