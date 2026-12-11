"""Incident management, investigation timeline, notes, and containment integration routes."""
from __future__ import annotations

import datetime as dt
import json
import uuid
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import require_roles
from app.models import (
    Alert,
    AuditLog,
    ContainmentAction,
    Device,
    Event,
    Incident,
    IncidentAlert,
    InvestigationNote,
    User,
)
from app.modules.incidents.correlator import correlate_alerts

router = APIRouter(tags=["incidents"])

SeverityType = Literal["low", "medium", "high", "critical"]
StatusType = Literal["new", "investigating", "contained", "resolved", "closed"]
NoteType = Literal["note", "finding", "evidence", "decision"]


def _utc_now() -> dt.datetime:
    return dt.datetime.now(dt.timezone.utc).replace(tzinfo=None)


def _audit(db: Session, actor: str, action: str, target: str = "", detail: str = "") -> None:
    db.add(AuditLog(at=_utc_now(), actor=actor, action=action, target=target, detail=detail))


def _inc_out(inc: Incident) -> dict:
    return {
        "id": inc.id,
        "incident_key": inc.incident_key,
        "title": inc.title,
        "description": inc.description,
        "severity": inc.severity,
        "status": inc.status,
        "category": inc.category,
        "detection_source": inc.detection_source,
        "subject_key": inc.subject_key,
        "device_key": inc.device_key,
        "assigned_to": inc.assigned_to,
        "resolution_summary": inc.resolution_summary,
        "created_by": inc.created_by,
        "created_at": inc.created_at.isoformat(),
        "updated_at": inc.updated_at.isoformat(),
        "closed_at": inc.closed_at.isoformat() if inc.closed_at else None,
    }


class IncidentCreateIn(BaseModel):
    title: str = Field(min_length=3, max_length=200)
    description: str = Field(default="", max_length=4000)
    severity: SeverityType = "medium"
    category: str = Field(default="insider_threat", max_length=64)
    detection_source: str = Field(default="insider_threat", max_length=64)
    subject_key: str | None = Field(default=None, max_length=64)
    device_key: str | None = Field(default=None, max_length=64)
    assigned_to: str | None = Field(default=None, max_length=254)
    alert_ids: list[int] = Field(default_factory=list)


class IncidentUpdateIn(BaseModel):
    title: str | None = Field(default=None, min_length=3, max_length=200)
    description: str | None = Field(default=None, max_length=4000)
    severity: SeverityType | None = None
    status: StatusType | None = None
    assigned_to: str | None = Field(default=None, max_length=254)
    resolution_summary: str | None = Field(default=None, max_length=4000)


class NoteCreateIn(BaseModel):
    note_type: NoteType = "note"
    content: str = Field(min_length=2, max_length=4000)


class AlertLinkIn(BaseModel):
    alert_id: int
    action: Literal["link", "unlink"] = "link"
    reason: str = Field(default="Manually associated by analyst", max_length=1000)


class IncidentContainmentIn(BaseModel):
    alert_id: int | None = None
    device_id: int | None = None
    action_type: Literal["isolate_folder", "lock_agent_sync", "quarantine_alert"]
    notes: str = Field(default="", max_length=1000)


@router.get("/api/incidents")
def list_incidents(
    q: str | None = None,
    status_: StatusType | None = Query(None, alias="status"),
    severity: SeverityType | None = None,
    category: str | None = None,
    assigned_to: str | None = None,
    sort: Literal["created_at", "updated_at", "severity"] = "updated_at",
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
    _: User = Depends(require_roles("security_analyst", "administrator")),
) -> dict:
    stmt = select(Incident)
    if status_:
        stmt = stmt.where(Incident.status == status_)
    if severity:
        stmt = stmt.where(Incident.severity == severity)
    if category:
        stmt = stmt.where(Incident.category == category)
    if assigned_to:
        stmt = stmt.where(Incident.assigned_to == assigned_to)
    if q:
        pat = f"%{q.strip()}%"
        stmt = stmt.where(
            or_(
                Incident.title.ilike(pat),
                Incident.incident_key.ilike(pat),
                Incident.subject_key.ilike(pat),
                Incident.description.ilike(pat),
            )
        )

    total = int(db.scalar(select(func.count()).select_from(stmt.subquery())) or 0)
    order_col = Incident.created_at.desc() if sort == "created_at" else (
        Incident.severity.asc() if sort == "severity" else Incident.updated_at.desc()
    )
    rows = db.scalars(stmt.order_by(order_col, Incident.id.desc()).offset(offset).limit(limit)).all()
    return {"total": total, "items": [_inc_out(i) for i in rows]}


@router.post("/api/incidents", status_code=status.HTTP_201_CREATED)
def create_incident(
    body: IncidentCreateIn,
    db: Session = Depends(get_db),
    analyst: User = Depends(require_roles("security_analyst", "administrator")),
) -> dict:
    now = _utc_now()
    if body.assigned_to:
        assignee = db.scalar(select(User).where(User.email == body.assigned_to.strip().lower(), User.is_active.is_(True)))
        if assignee is None:
            raise HTTPException(status.HTTP_404_NOT_FOUND, "Assigned analyst account not found")

    inc = Incident(
        incident_key=f"INC-{uuid.uuid4().hex[:8].upper()}",
        title=body.title.strip(),
        description=body.description.strip(),
        severity=body.severity,
        status="new",
        category=body.category.strip(),
        detection_source=body.detection_source.strip(),
        subject_key=body.subject_key.strip() if body.subject_key else None,
        device_key=body.device_key.strip() if body.device_key else None,
        assigned_to=body.assigned_to.strip().lower() if body.assigned_to else None,
        created_by=analyst.email,
        created_at=now,
        updated_at=now,
    )
    db.add(inc)
    db.flush()

    for aid in body.alert_ids:
        alert = db.get(Alert, aid)
        if alert is None:
            raise HTTPException(status.HTTP_404_NOT_FOUND, f"Alert {aid} not found")
        db.add(
            IncidentAlert(
                incident_id=inc.id,
                alert_id=aid,
                correlation_reason="Manually linked at incident creation",
                confidence=1.0,
                link_status="confirmed",
                linked_by=analyst.email,
                linked_at=now,
            )
        )

    _audit(db, analyst.email, "incident_created", target=inc.incident_key, detail=inc.title)
    db.commit()
    db.refresh(inc)
    return _inc_out(inc)


@router.post("/api/incidents/correlate")
def run_correlation(
    db: Session = Depends(get_db),
    analyst: User = Depends(require_roles("security_analyst", "administrator")),
) -> dict:
    return correlate_alerts(db, actor_email=analyst.email)


@router.get("/api/incidents/{incident_id}")
def get_incident_detail(
    incident_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(require_roles("security_analyst", "administrator")),
) -> dict:
    inc = db.get(Incident, incident_id)
    if inc is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Incident not found")

    links = db.execute(
        select(IncidentAlert, Alert)
        .join(Alert, IncidentAlert.alert_id == Alert.id)
        .where(IncidentAlert.incident_id == inc.id, IncidentAlert.link_status != "dismissed")
        .order_by(Alert.day.asc(), Alert.id.asc())
    ).all()

    alerts_out = []
    related_events_out = []
    origin_counts: dict[str, int] = {}
    timeline: list[dict] = []

    for link, alert in links:
        alerts_out.append({
            "id": alert.id,
            "user_id": alert.user_id,
            "department": alert.department,
            "day": alert.day.isoformat(),
            "risk_score": alert.risk_score,
            "severity": alert.severity,
            "status": alert.status,
            "reasons": alert.reasons,
            "reviewed_by": alert.reviewed_by,
            "correlation_reason": link.correlation_reason,
            "confidence": link.confidence,
            "link_status": link.link_status,
        })
        timeline.append({
            "at": alert.created_at.isoformat(),
            "kind": "alert",
            "title": f"Alert #{alert.id} ({alert.severity}, score {alert.risk_score})",
            "detail": link.correlation_reason,
            "actor": alert.reviewed_by or "detection_engine",
        })

        start = dt.datetime.combine(alert.day, dt.time.min)
        end = dt.datetime.combine(alert.day, dt.time.max)
        evs = db.scalars(
            select(Event)
            .where(Event.user_id == alert.user_id, Event.timestamp >= start, Event.timestamp <= end)
            .order_by(Event.timestamp.asc())
            .limit(100)
        ).all()
        for ev in evs:
            origin_counts[ev.origin] = origin_counts.get(ev.origin, 0) + 1
            related_events_out.append({
                "id": ev.id,
                "timestamp": ev.timestamp.isoformat(),
                "user_id": ev.user_id,
                "event_type": ev.event_type,
                "device_id": ev.device_id,
                "resource": ev.resource,
                "origin": ev.origin,
                "size_mb": ev.size_mb,
                "file_ext": ev.file_ext,
            })

    notes = db.scalars(
        select(InvestigationNote).where(InvestigationNote.incident_id == inc.id).order_by(InvestigationNote.created_at.asc())
    ).all()
    notes_out = [
        {
            "id": n.id,
            "author": n.author,
            "note_type": n.note_type,
            "content": n.content,
            "created_at": n.created_at.isoformat(),
        }
        for n in notes
    ]
    for n in notes:
        timeline.append({
            "at": n.created_at.isoformat(),
            "kind": f"investigation_{n.note_type}",
            "title": f"{n.note_type.title()} by {n.author}",
            "detail": n.content,
            "actor": n.author,
        })

    alert_ids = [a["id"] for a in alerts_out]
    containment_stmt = select(ContainmentAction).where(
        or_(
            ContainmentAction.incident_id == inc.id,
            ContainmentAction.alert_id.in_(alert_ids) if alert_ids else False,
        )
    ).order_by(ContainmentAction.created_at.asc())
    containments = db.scalars(containment_stmt).all()
    containments_out = [
        {
            "id": c.id,
            "alert_id": c.alert_id,
            "incident_id": c.incident_id,
            "action_type": c.action_type,
            "status": c.status,
            "requested_by": c.requested_by,
            "decided_by": c.decided_by,
            "notes": c.notes,
            "created_at": c.created_at.isoformat(),
            "decided_at": c.decided_at.isoformat() if c.decided_at else None,
        }
        for c in containments
    ]
    for c in containments:
        timeline.append({
            "at": c.created_at.isoformat(),
            "kind": "containment",
            "title": f"Containment {c.action_type} ({c.status})",
            "detail": c.notes or f"Requested by {c.requested_by}",
            "actor": c.decided_by or c.requested_by,
        })

    timeline.sort(key=lambda item: item["at"])

    return {
        "incident": _inc_out(inc),
        "alerts": alerts_out,
        "events": related_events_out[:100],
        "event_origins": origin_counts,
        "notes": notes_out,
        "containments": containments_out,
        "timeline": timeline,
    }


@router.patch("/api/incidents/{incident_id}")
def update_incident(
    incident_id: int,
    body: IncidentUpdateIn,
    db: Session = Depends(get_db),
    analyst: User = Depends(require_roles("security_analyst", "administrator")),
) -> dict:
    inc = db.get(Incident, incident_id)
    if inc is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Incident not found")

    changes: list[str] = []
    if body.title is not None:
        inc.title = body.title.strip()
        changes.append("title")
    if body.description is not None:
        inc.description = body.description.strip()
        changes.append("description")
    if body.severity is not None and body.severity != inc.severity:
        changes.append(f"severity:{inc.severity}->{body.severity}")
        inc.severity = body.severity
    if body.status is not None and body.status != inc.status:
        changes.append(f"status:{inc.status}->{body.status}")
        inc.status = body.status
        inc.closed_at = _utc_now() if body.status in {"resolved", "closed"} else None
    if body.assigned_to is not None:
        clean_assignee = body.assigned_to.strip().lower()
        if clean_assignee:
            assignee = db.scalar(select(User).where(User.email == clean_assignee, User.is_active.is_(True)))
            if assignee is None:
                raise HTTPException(status.HTTP_404_NOT_FOUND, "Assigned analyst account not found")
            inc.assigned_to = clean_assignee
        else:
            inc.assigned_to = None
        changes.append(f"assigned_to={inc.assigned_to}")
    if body.resolution_summary is not None:
        inc.resolution_summary = body.resolution_summary.strip()
        changes.append("resolution_summary")

    inc.updated_at = _utc_now()
    _audit(db, analyst.email, "incident_updated", target=inc.incident_key, detail=", ".join(changes) or "no_change")
    db.commit()
    db.refresh(inc)
    return _inc_out(inc)


@router.post("/api/incidents/{incident_id}/notes", status_code=status.HTTP_201_CREATED)
def add_investigation_note(
    incident_id: int,
    body: NoteCreateIn,
    db: Session = Depends(get_db),
    analyst: User = Depends(require_roles("security_analyst", "administrator")),
) -> dict:
    inc = db.get(Incident, incident_id)
    if inc is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Incident not found")

    now = _utc_now()
    note = InvestigationNote(
        incident_id=inc.id,
        author=analyst.email,
        note_type=body.note_type,
        content=body.content.strip(),
        created_at=now,
    )
    db.add(note)
    inc.updated_at = now
    db.flush()
    _audit(db, analyst.email, "investigation_note_added", target=inc.incident_key, detail=f"type={body.note_type}")
    db.commit()
    return {
        "id": note.id,
        "incident_id": note.incident_id,
        "author": note.author,
        "note_type": note.note_type,
        "content": note.content,
        "created_at": note.created_at.isoformat(),
    }


@router.post("/api/incidents/{incident_id}/alerts")
def modify_incident_alert(
    incident_id: int,
    body: AlertLinkIn,
    db: Session = Depends(get_db),
    analyst: User = Depends(require_roles("security_analyst", "administrator")),
) -> dict:
    inc = db.get(Incident, incident_id)
    if inc is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Incident not found")
    alert = db.get(Alert, body.alert_id)
    if alert is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Alert not found")

    link = db.scalar(
        select(IncidentAlert).where(IncidentAlert.incident_id == inc.id, IncidentAlert.alert_id == alert.id)
    )
    now = _utc_now()
    if body.action == "link":
        if link is None:
            link = IncidentAlert(
                incident_id=inc.id,
                alert_id=alert.id,
                correlation_reason=body.reason.strip(),
                confidence=1.0,
                link_status="confirmed",
                linked_by=analyst.email,
                linked_at=now,
            )
            db.add(link)
        else:
            link.link_status = "confirmed"
            link.correlation_reason = body.reason.strip()
            link.linked_by = analyst.email
            link.linked_at = now
        _audit(db, analyst.email, "incident_alert_linked", target=inc.incident_key, detail=f"alert:{alert.id}")
    else:
        if link is None:
            raise HTTPException(status.HTTP_404_NOT_FOUND, "Alert is not linked to this incident")
        link.link_status = "dismissed"
        _audit(db, analyst.email, "incident_alert_unlinked", target=inc.incident_key, detail=f"alert:{alert.id}")

    inc.updated_at = now
    db.commit()
    return {"ok": True, "incident_id": inc.id, "alert_id": alert.id, "link_status": link.link_status}


@router.post("/api/incidents/{incident_id}/containment", status_code=status.HTTP_201_CREATED)
def request_incident_containment(
    incident_id: int,
    body: IncidentContainmentIn,
    db: Session = Depends(get_db),
    analyst: User = Depends(require_roles("security_analyst", "administrator")),
) -> dict:
    inc = db.get(Incident, incident_id)
    if inc is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Incident not found")

    alert_id = body.alert_id
    if alert_id is None:
        first_link = db.scalar(
            select(IncidentAlert)
            .where(IncidentAlert.incident_id == inc.id, IncidentAlert.link_status != "dismissed")
            .order_by(IncidentAlert.id.asc())
        )
        if first_link is None:
            raise HTTPException(status.HTTP_400_BAD_REQUEST, "Incident has no linked alert for containment")
        alert_id = first_link.alert_id
    elif db.get(Alert, alert_id) is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Alert not found")

    if body.device_id is not None and db.get(Device, body.device_id) is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Device not found")

    now = _utc_now()
    action = ContainmentAction(
        alert_id=alert_id,
        incident_id=inc.id,
        device_id=body.device_id,
        action_type=body.action_type,
        status="pending_approval",
        requested_by=analyst.email,
        notes=body.notes.strip(),
        created_at=now,
    )
    db.add(action)
    inc.updated_at = now
    db.flush()
    _audit(
        db,
        analyst.email,
        "containment_requested",
        target=f"containment:{action.id}",
        detail=json.dumps({"incident": inc.incident_key, "alert": alert_id, "type": body.action_type}),
    )
    db.commit()
    return {
        "id": action.id,
        "incident_id": inc.id,
        "alert_id": alert_id,
        "action_type": action.action_type,
        "status": action.status,
        "requested_by": action.requested_by,
    }
