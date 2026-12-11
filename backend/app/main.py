"""VIGIL HTTP API. Serves the public website and the analyst dashboard from the same origin."""
from __future__ import annotations

import datetime as dt
import io
import json
import logging
from contextlib import asynccontextmanager

import pandas as pd
from fastapi import Depends, FastAPI, Header, HTTPException, Query, status
from fastapi.responses import Response
from fastapi.staticfiles import StaticFiles
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app import pipeline
from app.config import ADMIN_KEY, EVALUATION_PATH, SITE_DIR
from app.db import get_db, init_db
from app.models import Alert, AuditLog, ContactMessage, Event, UserDay
from app.schemas import ContactIn, EventsIn, ReviewIn

log = logging.getLogger("vigil")


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    if not ADMIN_KEY:
        log.warning("VIGIL_ADMIN_KEY is not set: admin endpoints are open. Set it before deploying.")
    yield


app = FastAPI(
    title="VIGIL API",
    version="1.0.0",
    description="Insider threat and ransomware detection: rules, Isolation Forest, and analyst review.",
    lifespan=lifespan,
)


def require_admin(x_admin_key: str | None = Header(default=None)) -> str:
    if ADMIN_KEY and x_admin_key != ADMIN_KEY:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Missing or wrong X-Admin-Key header")
    return x_admin_key or "anonymous"


def _utc_now() -> dt.datetime:
    return dt.datetime.now(dt.timezone.utc).replace(tzinfo=None)


def _audit(db: Session, actor: str, action: str, target: str = "", detail: str = "") -> None:
    db.add(AuditLog(at=_utc_now(), actor=actor, action=action, target=target, detail=detail))


def _alert_out(a: Alert) -> dict:
    return {
        "id": a.id, "user_id": a.user_id, "department": a.department, "day": a.day.isoformat(),
        "risk_score": a.risk_score, "severity": a.severity, "status": a.status,
        "reasons": a.reasons, "created_at": a.created_at.isoformat(),
        "reviewed_by": a.reviewed_by, "review_notes": a.review_notes,
        "reviewed_at": a.reviewed_at.isoformat() if a.reviewed_at else None,
    }


def _day_out(u: UserDay) -> dict:
    return {
        "user_id": u.user_id, "department": u.department, "role": u.role, "day": u.day.isoformat(),
        "risk_score": u.risk_score, "severity": u.severity, "rule_points": u.rule_points,
        "ml_percentile": u.ml_percentile, "features": u.features, "reasons": u.reasons,
    }


# ---------- health and summary ----------

@app.get("/api/health", tags=["system"])
def health() -> dict:
    return {"status": "ok", "time": _utc_now().isoformat(timespec="seconds")}


@app.get("/api/stats", tags=["system"])
def stats(db: Session = Depends(get_db)) -> dict:
    alerts_by_status = dict(db.execute(select(Alert.status, func.count()).group_by(Alert.status)).all())
    alerts_by_severity = dict(db.execute(select(Alert.severity, func.count()).group_by(Alert.severity)).all())
    return {
        "events": db.scalar(select(func.count()).select_from(Event)) or 0,
        "user_days": db.scalar(select(func.count()).select_from(UserDay)) or 0,
        "alerts_by_status": alerts_by_status,
        "alerts_by_severity": alerts_by_severity,
    }


# ---------- ingestion and scoring ----------

@app.post("/api/events", status_code=status.HTTP_201_CREATED, tags=["pipeline"])
def post_events(body: EventsIn, db: Session = Depends(get_db), actor: str = Depends(require_admin)) -> dict:
    users = pipeline.insert_events(db, body.events)
    summary = pipeline.rescore(db, user_ids=users)
    _audit(db, actor, "events_ingested", detail=f"{len(body.events)} events, {len(users)} users")
    db.commit()
    return {"ingested": len(body.events), **summary}


@app.get("/api/user-days", tags=["pipeline"])
def list_user_days(
    user_id: str | None = None,
    min_risk: float = Query(0, ge=0, le=100),
    limit: int = Query(100, ge=1, le=1000),
    db: Session = Depends(get_db),
) -> list[dict]:
    stmt = select(UserDay).where(UserDay.risk_score >= min_risk)
    if user_id:
        stmt = stmt.where(UserDay.user_id == user_id)
    rows = db.scalars(stmt.order_by(UserDay.risk_score.desc(), UserDay.day.desc()).limit(limit))
    return [_day_out(u) for u in rows]


# ---------- alerts and analyst review ----------

@app.get("/api/alerts", tags=["alerts"])
def list_alerts(
    status_: str | None = Query(None, alias="status", pattern="^(open|approved|dismissed|escalated)$"),
    severity: str | None = Query(None, pattern="^(low|medium|high|critical)$"),
    limit: int = Query(100, ge=1, le=1000),
    db: Session = Depends(get_db),
) -> list[dict]:
    stmt = select(Alert)
    if status_:
        stmt = stmt.where(Alert.status == status_)
    if severity:
        stmt = stmt.where(Alert.severity == severity)
    rows = db.scalars(stmt.order_by(Alert.risk_score.desc(), Alert.day.desc()).limit(limit))
    return [_alert_out(a) for a in rows]


@app.get("/api/alerts/{alert_id}", tags=["alerts"])
def get_alert(alert_id: int, db: Session = Depends(get_db)) -> dict:
    a = db.get(Alert, alert_id)
    if a is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Alert not found")
    return _alert_out(a)


@app.post("/api/alerts/{alert_id}/review", tags=["alerts"])
def review_alert(alert_id: int, body: ReviewIn, db: Session = Depends(get_db),
                 actor: str = Depends(require_admin)) -> dict:
    a = db.get(Alert, alert_id)
    if a is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Alert not found")
    previous = a.status
    a.status = body.decision
    a.reviewed_by = body.analyst
    a.review_notes = body.notes
    a.reviewed_at = _utc_now()
    _audit(db, body.analyst, "alert_reviewed", target=f"alert:{a.id}",
           detail=json.dumps({"from": previous, "to": body.decision, "notes": body.notes}))
    db.commit()
    return _alert_out(a)


@app.get("/api/audit", tags=["alerts"])
def audit_log(limit: int = Query(100, ge=1, le=1000), db: Session = Depends(get_db),
              _: str = Depends(require_admin)) -> list[dict]:
    rows = db.scalars(select(AuditLog).order_by(AuditLog.id.desc()).limit(limit))
    return [{"id": r.id, "at": r.at.isoformat(), "actor": r.actor, "action": r.action,
             "target": r.target, "detail": r.detail} for r in rows]


@app.get("/api/export/alerts", tags=["alerts"])
def export_alerts(format: str = Query("csv", pattern="^(csv|json)$"),
                  db: Session = Depends(get_db), _: str = Depends(require_admin)) -> Response:
    rows = [_alert_out(a) for a in db.scalars(select(Alert).order_by(Alert.id))]
    if format == "json":
        return Response(json.dumps(rows, indent=2), media_type="application/json",
                        headers={"Content-Disposition": "attachment; filename=vigil-alerts.json"})
    frame = pd.DataFrame(rows)
    if not frame.empty:
        frame["reasons"] = frame["reasons"].apply(lambda r: " | ".join(x["message"] for x in r))
    buf = io.StringIO()
    frame.to_csv(buf, index=False)
    return Response(buf.getvalue(), media_type="text/csv",
                    headers={"Content-Disposition": "attachment; filename=vigil-alerts.csv"})


# ---------- evaluation ----------

@app.get("/api/evaluation", tags=["model"])
def evaluation() -> dict:
    if not EVALUATION_PATH.exists():
        raise HTTPException(status.HTTP_404_NOT_FOUND, "No evaluation yet. Run: python -m app.cli init-demo")
    return json.loads(EVALUATION_PATH.read_text())


# ---------- website contact form ----------

@app.post("/api/contact", status_code=status.HTTP_201_CREATED, tags=["website"])
def contact(body: ContactIn, db: Session = Depends(get_db)) -> dict:
    db.add(ContactMessage(name=body.name.strip(), email=str(body.email), company=body.company.strip(),
                          subject=body.subject.strip(), message=body.message.strip(), at=_utc_now()))
    db.commit()
    return {"ok": True, "message": "Thanks, we will reply by email."}


@app.get("/api/contact", tags=["website"])
def list_contact(db: Session = Depends(get_db), _: str = Depends(require_admin)) -> list[dict]:
    rows = db.scalars(select(ContactMessage).order_by(ContactMessage.id.desc()).limit(200))
    return [{"id": r.id, "at": r.at.isoformat(), "name": r.name, "email": r.email,
             "company": r.company, "subject": r.subject, "message": r.message} for r in rows]


# ---------- website (static) ----------

if SITE_DIR.exists():
    app.mount("/", StaticFiles(directory=SITE_DIR, html=True), name="site")
