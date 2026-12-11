"""RansomGuard endpoint event ingestion and analyst-approved containment routes."""
from __future__ import annotations

import datetime as dt
import json
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import require_agent, require_roles
from app.models import Alert, AuditLog, ContainmentAction, Device, EndpointAgent, Event, User
from app.modules.insider_threat import pipeline
from app.modules.ransomguard.detector import evaluate_ransomguard_batch
from app.schemas import EventsIn

router = APIRouter(tags=["ransomguard"])


def _utc_now() -> dt.datetime:
    return dt.datetime.now(dt.timezone.utc).replace(tzinfo=None)


class ContainmentRequestIn(BaseModel):
    alert_id: int
    incident_id: int | None = None
    device_id: int | None = None
    action_type: Literal["isolate_folder", "lock_agent_sync", "quarantine_alert"]
    notes: str = Field(default="", max_length=1000)


class ContainmentDecisionIn(BaseModel):
    decision: Literal["approved", "rejected"]
    notes: str = Field(default="", max_length=1000)


@router.post("/api/agent/events", status_code=status.HTTP_201_CREATED)
def ingest_agent_events(
    body: EventsIn,
    auth: tuple[Device, EndpointAgent] = Depends(require_agent),
    db: Session = Depends(get_db),
) -> dict:
    """Ingest genuine macOS endpoint agent events with deduplication and RansomGuard + Insider Threat scoring."""
    device, _ = auth

    # Enforce endpoint_agent provenance and authenticated device_id
    normalized = [
        e.model_copy(update={"origin": "endpoint_agent", "device_id": device.device_key})
        for e in body.events
    ]

    users, inserted, skipped = pipeline.insert_events(db, normalized, origin_override="endpoint_agent")
    rescore_summary = pipeline.rescore(db, user_ids=users) if users else {
        "user_days_scored": 0, "alerts_created": 0, "alerts_updated": 0, "ml_model_loaded": False
    }

    rg = evaluate_ransomguard_batch(normalized) if inserted > 0 else {
        "risk_score": 0.0, "severity": "low", "triggered": False, "reasons": []
    }

    if rg["triggered"] and users:
        uid = sorted(users)[0]
        day = max(
            (e.timestamp.astimezone(dt.timezone.utc).date() if e.timestamp.tzinfo else e.timestamp.date())
            for e in normalized
        )
        existing = db.scalar(select(Alert).where(Alert.user_id == uid, Alert.day == day))
        if existing is None:
            db.add(
                Alert(
                    user_id=uid,
                    department=normalized[0].department,
                    day=day,
                    risk_score=rg["risk_score"],
                    severity=rg["severity"],
                    status="open",
                    reasons=rg["reasons"],
                )
            )
        elif existing.status == "open":
            if rg["risk_score"] > existing.risk_score:
                existing.risk_score = rg["risk_score"]
                existing.severity = rg["severity"]
            existing.reasons = [*existing.reasons, *rg["reasons"]]
        db.add(
            AuditLog(
                at=_utc_now(),
                actor=f"agent:{device.device_key}",
                action="ransomguard_triggered",
                target=f"user:{uid}",
                detail=json.dumps({"score": rg["risk_score"], "severity": rg["severity"]}),
            )
        )
        db.commit()

    return {
        "ingested": inserted,
        "duplicates_skipped": skipped,
        "origin": "endpoint_agent",
        "ransomguard": rg,
        "rescore": rescore_summary,
    }


@router.get("/api/ransomguard/status")
def ransomguard_status(
    db: Session = Depends(get_db),
    _: User = Depends(require_roles("security_analyst", "administrator")),
) -> dict:
    endpoint_events = db.scalar(
        select(func.count()).select_from(Event).where(Event.origin == "endpoint_agent")
    ) or 0
    simulated_events = db.scalar(
        select(func.count()).select_from(Event).where(Event.origin == "simulated")
    ) or 0
    actions = db.scalars(select(ContainmentAction).order_by(ContainmentAction.id.desc()).limit(50)).all()
    return {
        "endpoint_events": endpoint_events,
        "simulated_events": simulated_events,
        "containment_actions": [
            {
                "id": a.id,
                "alert_id": a.alert_id,
                "device_id": a.device_id,
                "action_type": a.action_type,
                "status": a.status,
                "requested_by": a.requested_by,
                "decided_by": a.decided_by,
                "notes": a.notes,
                "created_at": a.created_at.isoformat(),
                "decided_at": a.decided_at.isoformat() if a.decided_at else None,
            }
            for a in actions
        ],
    }


@router.post("/api/ransomguard/containment", status_code=status.HTTP_201_CREATED)
def request_containment(
    body: ContainmentRequestIn,
    db: Session = Depends(get_db),
    analyst: User = Depends(require_roles("security_analyst", "administrator")),
) -> dict:
    if db.get(Alert, body.alert_id) is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Alert not found")
    if body.device_id is not None and db.get(Device, body.device_id) is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Device not found")

    action = ContainmentAction(
        alert_id=body.alert_id,
        incident_id=body.incident_id,
        device_id=body.device_id,
        action_type=body.action_type,
        status="pending_approval",
        requested_by=analyst.email,
        notes=body.notes.strip(),
        created_at=_utc_now(),
    )
    db.add(action)
    db.flush()
    db.add(
        AuditLog(
            at=_utc_now(),
            actor=analyst.email,
            action="containment_requested",
            target=f"containment:{action.id}",
            detail=f"alert:{body.alert_id}, type={body.action_type}",
        )
    )
    db.commit()
    return {
        "id": action.id,
        "alert_id": action.alert_id,
        "status": action.status,
        "requested_by": action.requested_by,
        "action_type": action.action_type,
    }


@router.post("/api/ransomguard/containment/{action_id}/decide")
def decide_containment(
    action_id: int,
    body: ContainmentDecisionIn,
    db: Session = Depends(get_db),
    analyst: User = Depends(require_roles("security_analyst", "administrator")),
) -> dict:
    action = db.get(ContainmentAction, action_id)
    if action is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Containment action not found")
    action.status = body.decision
    action.decided_by = analyst.email
    action.decided_at = _utc_now()
    if body.notes:
        action.notes = body.notes.strip()
    db.add(
        AuditLog(
            at=_utc_now(),
            actor=analyst.email,
            action="containment_decided",
            target=f"containment:{action.id}",
            detail=f"decision={body.decision}",
        )
    )
    db.commit()
    return {
        "id": action.id,
        "status": action.status,
        "decided_by": action.decided_by,
        "decided_at": action.decided_at.isoformat(),
    }
