"""System health and summary endpoints."""
from __future__ import annotations

import datetime as dt

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import require_roles
from app.models import Alert, Event, User, UserDay

router = APIRouter(tags=["system"])


def _utc_now() -> dt.datetime:
    return dt.datetime.now(dt.timezone.utc).replace(tzinfo=None)


@router.get("/api/health")
def health() -> dict:
    return {"status": "ok", "time": _utc_now().isoformat(timespec="seconds")}


@router.get("/api/stats")
def stats(
    db: Session = Depends(get_db),
    _: User = Depends(require_roles("security_analyst", "administrator")),
) -> dict:
    alerts_by_status = dict(db.execute(select(Alert.status, func.count()).group_by(Alert.status)).all())
    alerts_by_severity = dict(db.execute(select(Alert.severity, func.count()).group_by(Alert.severity)).all())
    return {
        "events": db.scalar(select(func.count()).select_from(Event)) or 0,
        "user_days": db.scalar(select(func.count()).select_from(UserDay)) or 0,
        "alerts_by_status": alerts_by_status,
        "alerts_by_severity": alerts_by_severity,
    }
