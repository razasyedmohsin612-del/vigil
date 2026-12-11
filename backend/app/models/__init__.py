"""ORM model registry.

Importing `app.models` registers all SQLAlchemy models with `Base.metadata`
and preserves backward-compatible imports such as `from app.models import Alert, Event`.
"""
from app.models.alert import Alert, UserDay
from app.models.audit import AuditLog, ContactMessage
from app.models.device import ContainmentAction, Device, EndpointAgent, ProtectedFolder
from app.models.event import Event
from app.models.incident import Incident, IncidentAlert, InvestigationNote
from app.models.organization import Organization, _utc_now
from app.models.subject import Subject
from app.models.user import User, UserSession

_now = _utc_now

__all__ = [
    "Alert",
    "AuditLog",
    "ContactMessage",
    "ContainmentAction",
    "Device",
    "EndpointAgent",
    "Event",
    "Incident",
    "IncidentAlert",
    "InvestigationNote",
    "Organization",
    "ProtectedFolder",
    "Subject",
    "User",
    "UserDay",
    "UserSession",
    "_now",
]
