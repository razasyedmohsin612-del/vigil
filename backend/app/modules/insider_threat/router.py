"""Insider-threat ingestion, scoring, alert review, audit, export, and evaluation routes."""
from __future__ import annotations

import datetime as dt
import io
import json

import pandas as pd
from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import EVALUATION_PATH
from app.core.database import get_db
from app.core.security import require_roles
from app.models import Alert, AuditLog, User, UserDay
from app.modules.insider_threat import pipeline
from app.schemas import EventsIn, ReviewIn

router = APIRouter()


def _utc_now() -> dt.datetime:
    return dt.datetime.now(dt.timezone.utc).replace(tzinfo=None)


def _audit(db: Session, actor: str, action: str, target: str = "", detail: str = "") -> None:
    db.add(AuditLog(at=_utc_now(), actor=actor, action=action, target=target, detail=detail))


def _alert_out(a: Alert) -> dict:
    return {
        "id": a.id,
        "user_id": a.user_id,
        "department": a.department,
        "day": a.day.isoformat(),
        "risk_score": a.risk_score,
        "severity": a.severity,
        "status": a.status,
        "reasons": a.reasons,
        "created_at": a.created_at.isoformat(),
        "reviewed_by": a.reviewed_by,
        "review_notes": a.review_notes,
        "reviewed_at": a.reviewed_at.isoformat() if a.reviewed_at else None,
    }


def _day_out(u: UserDay) -> dict:
    return {
        "user_id": u.user_id,
        "department": u.department,
        "role": u.role,
        "day": u.day.isoformat(),
        "risk_score": u.risk_score,
        "severity": u.severity,
        "rule_points": u.rule_points,
        "ml_percentile": u.ml_percentile,
        "features": u.features,
        "reasons": u.reasons,
    }


@router.post("/api/events", status_code=status.HTTP_201_CREATED, tags=["pipeline"])
def post_events(
    body: EventsIn,
    db: Session = Depends(get_db),
    admin: User = Depends(require_roles("administrator")),
) -> dict:
    users = pipeline.insert_events(db, body.events)
    summary = pipeline.rescore(db, user_ids=users)
    _audit(db, admin.email, "events_ingested", detail=f"{len(body.events)} events, {len(users)} users")
    db.commit()
    return {"ingested": len(body.events), **summary}


@router.get("/api/user-days", tags=["pipeline"])
def list_user_days(
    user_id: str | None = None,
    min_risk: float = Query(0, ge=0, le=100),
    limit: int = Query(100, ge=1, le=1000),
    db: Session = Depends(get_db),
    _: User = Depends(require_roles("security_analyst", "administrator")),
) -> list[dict]:
    stmt = select(UserDay).where(UserDay.risk_score >= min_risk)
    if user_id:
        stmt = stmt.where(UserDay.user_id == user_id)
    rows = db.scalars(stmt.order_by(UserDay.risk_score.desc(), UserDay.day.desc()).limit(limit))
    return [_day_out(u) for u in rows]


@router.get("/api/alerts", tags=["alerts"])
def list_alerts(
    status_: str | None = Query(None, alias="status", pattern="^(open|approved|dismissed|escalated)$"),
    severity: str | None = Query(None, pattern="^(low|medium|high|critical)$"),
    limit: int = Query(100, ge=1, le=1000),
    db: Session = Depends(get_db),
    _: User = Depends(require_roles("security_analyst", "administrator")),
) -> list[dict]:
    stmt = select(Alert)
    if status_:
        stmt = stmt.where(Alert.status == status_)
    if severity:
        stmt = stmt.where(Alert.severity == severity)
    rows = db.scalars(stmt.order_by(Alert.risk_score.desc(), Alert.day.desc()).limit(limit))
    return [_alert_out(a) for a in rows]


@router.get("/api/alerts/{alert_id}", tags=["alerts"])
def get_alert(
    alert_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(require_roles("security_analyst", "administrator")),
) -> dict:
    a = db.get(Alert, alert_id)
    if a is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Alert not found")
    return _alert_out(a)


@router.post("/api/alerts/{alert_id}/review", tags=["alerts"])
def review_alert(
    alert_id: int,
    body: ReviewIn,
    db: Session = Depends(get_db),
    analyst: User = Depends(require_roles("security_analyst", "administrator")),
) -> dict:
    a = db.get(Alert, alert_id)
    if a is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Alert not found")
    previous = a.status
    a.status = body.decision
    # Derive analyst identity strictly from the verified backend session, never body.analyst.
    a.reviewed_by = analyst.email
    a.review_notes = body.notes
    a.reviewed_at = _utc_now()
    _audit(
        db,
        analyst.email,
        "alert_reviewed",
        target=f"alert:{a.id}",
        detail=json.dumps({"from": previous, "to": body.decision, "notes": body.notes}),
    )
    db.commit()
    return _alert_out(a)


@router.get("/api/audit", tags=["alerts"])
def audit_log(
    limit: int = Query(100, ge=1, le=1000),
    db: Session = Depends(get_db),
    _: User = Depends(require_roles("security_analyst", "administrator")),
) -> list[dict]:
    rows = db.scalars(select(AuditLog).order_by(AuditLog.id.desc()).limit(limit))
    return [
        {"id": r.id, "at": r.at.isoformat(), "actor": r.actor, "action": r.action, "target": r.target, "detail": r.detail}
        for r in rows
    ]


@router.get("/api/export/alerts", tags=["alerts"])
def export_alerts(
    format: str = Query("csv", pattern="^(csv|json)$"),
    db: Session = Depends(get_db),
    _: User = Depends(require_roles("security_analyst", "administrator")),
) -> Response:
    rows = [_alert_out(a) for a in db.scalars(select(Alert).order_by(Alert.id))]
    if format == "json":
        return Response(
            json.dumps(rows, indent=2),
            media_type="application/json",
            headers={"Content-Disposition": "attachment; filename=vigil-alerts.json"},
        )
    frame = pd.DataFrame(rows)
    if not frame.empty:
        frame["reasons"] = frame["reasons"].apply(lambda r: " | ".join(x["message"] for x in r))
    buf = io.StringIO()
    frame.to_csv(buf, index=False)
    return Response(
        buf.getvalue(),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=vigil-alerts.csv"},
    )


@router.get("/api/evaluation", tags=["model"])
def evaluation(_: User = Depends(require_roles("security_analyst", "administrator"))) -> dict:
    if not EVALUATION_PATH.exists():
        raise HTTPException(status.HTTP_404_NOT_FOUND, "No evaluation yet. Run: python -m app.cli init-demo")
    return json.loads(EVALUATION_PATH.read_text())
