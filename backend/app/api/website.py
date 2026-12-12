"""Website contact form and Admin Contact Inbox endpoints."""
from __future__ import annotations

import datetime as dt
import time
from collections import defaultdict

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import require_roles
from app.models import AuditLog, ContactMessage, User
from app.schemas.website import ContactIn, ContactReadUpdate
from app.services.email import send_contact_notification

router = APIRouter(tags=["website"])

_CONTACT_RATE: dict[str, list[float]] = defaultdict(list)
_RATE_WINDOW_SECONDS = 600
_RATE_MAX_REQUESTS = 5


def _utc_now() -> dt.datetime:
    return dt.datetime.now(dt.timezone.utc).replace(tzinfo=None)


def _check_contact_rate_limit(ip: str) -> None:
    now = time.monotonic()
    recent = [t for t in _CONTACT_RATE[ip] if now - t < _RATE_WINDOW_SECONDS]
    _CONTACT_RATE[ip] = recent
    if len(recent) >= _RATE_MAX_REQUESTS:
        raise HTTPException(
            status.HTTP_429_TOO_MANY_REQUESTS,
            "Too many contact submissions from this address. Please try again later.",
        )
    _CONTACT_RATE[ip].append(now)


def _serialize_contact(r: ContactMessage) -> dict:
    return {
        "id": r.id,
        "at": r.at.isoformat() if r.at else None,
        "updated_at": r.updated_at.isoformat() if r.updated_at else None,
        "name": r.name,
        "email": r.email,
        "company": r.company,
        "subject": r.subject,
        "message": r.message,
        "is_read": bool(r.is_read),
        "read_at": r.read_at.isoformat() if r.read_at else None,
        "email_status": r.email_status or "pending",
        "email_provider_id": r.email_provider_id,
        "email_error": r.email_error or "",
        "email_sent_at": r.email_sent_at.isoformat() if r.email_sent_at else None,
    }


@router.post("/api/contact", status_code=status.HTTP_201_CREATED)
def contact(body: ContactIn, request: Request, db: Session = Depends(get_db)) -> dict:
    ip = request.client.host if request.client else "unknown"
    _check_contact_rate_limit(ip)

    # Honeypot bot trap: silently succeed without persisting or emailing
    if body.website.strip():
        return {"ok": True, "id": None, "email_status": "skipped", "message": "Thanks, we will reply by email."}

    now = _utc_now()
    row = ContactMessage(
        name=body.name.strip(),
        email=str(body.email).strip(),
        company=body.company.strip(),
        subject=body.subject.strip(),
        message=body.message.strip(),
        at=now,
        updated_at=now,
        is_read=False,
        email_status="pending",
    )
    db.add(row)
    db.commit()
    db.refresh(row)

    # Attempt notification after persistence; never fail submission if Resend fails
    result = send_contact_notification(row)
    row.email_status = result.status
    row.email_provider_id = result.provider_id
    row.email_error = result.error[:500] if result.error else ""
    if result.status == "sent":
        row.email_sent_at = _utc_now()
    row.updated_at = _utc_now()
    db.commit()

    return {
        "ok": True,
        "id": row.id,
        "at": row.at.isoformat(),
        "email_status": row.email_status,
        "message": "Thanks, your message has been received. We will reply by email.",
    }


@router.get("/api/contact/stats")
def contact_stats(
    db: Session = Depends(get_db),
    _: User = Depends(require_roles("administrator")),
) -> dict:
    total = db.scalar(select(func.count(ContactMessage.id))) or 0
    unread = db.scalar(select(func.count(ContactMessage.id)).where(ContactMessage.is_read.is_(False))) or 0
    read = total - unread
    email_failed = (
        db.scalar(select(func.count(ContactMessage.id)).where(ContactMessage.email_status == "failed")) or 0
    )
    return {"total": total, "unread": unread, "read": read, "email_failed": email_failed}


@router.get("/api/contact")
def list_contact(
    q: str = Query(default="", max_length=120),
    read_status: str = Query(default="all"),
    date_from: str = Query(default=""),
    date_to: str = Query(default=""),
    limit: int = Query(default=25, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    _: User = Depends(require_roles("administrator")),
) -> dict:
    stmt = select(ContactMessage)
    count_stmt = select(func.count(ContactMessage.id))

    filters = []
    if q.strip():
        like = f"%{q.strip()}%"
        filters.append(
            or_(
                ContactMessage.name.ilike(like),
                ContactMessage.email.ilike(like),
                ContactMessage.subject.ilike(like),
                ContactMessage.message.ilike(like),
                ContactMessage.company.ilike(like),
            )
        )
    if read_status == "unread":
        filters.append(ContactMessage.is_read.is_(False))
    elif read_status == "read":
        filters.append(ContactMessage.is_read.is_(True))

    if date_from.strip():
        try:
            start_dt = dt.datetime.fromisoformat(date_from.strip())
            filters.append(ContactMessage.at >= start_dt)
        except ValueError:
            raise HTTPException(status.HTTP_400_BAD_REQUEST, "Invalid date_from format")
    if date_to.strip():
        try:
            end_dt = dt.datetime.fromisoformat(date_to.strip())
            if len(date_to.strip()) == 10:
                end_dt = end_dt + dt.timedelta(days=1)
            filters.append(ContactMessage.at < end_dt)
        except ValueError:
            raise HTTPException(status.HTTP_400_BAD_REQUEST, "Invalid date_to format")

    for f in filters:
        stmt = stmt.where(f)
        count_stmt = count_stmt.where(f)

    total = db.scalar(count_stmt) or 0
    rows = db.scalars(stmt.order_by(ContactMessage.id.desc()).offset(offset).limit(limit)).all()
    return {"total": total, "items": [_serialize_contact(r) for r in rows]}


@router.get("/api/contact/{message_id}")
def get_contact(
    message_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(require_roles("administrator")),
) -> dict:
    row = db.get(ContactMessage, message_id)
    if row is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Contact message not found")
    return _serialize_contact(row)


@router.patch("/api/contact/{message_id}/read")
def update_contact_read(
    message_id: int,
    body: ContactReadUpdate,
    db: Session = Depends(get_db),
    admin: User = Depends(require_roles("administrator")),
) -> dict:
    row = db.get(ContactMessage, message_id)
    if row is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Contact message not found")
    row.is_read = body.is_read
    row.read_at = _utc_now() if body.is_read else None
    row.updated_at = _utc_now()
    db.add(
        AuditLog(
            at=_utc_now(),
            actor=admin.email,
            action="contact_mark_read" if body.is_read else "contact_mark_unread",
            target=f"contact:{message_id}",
            detail=f"is_read={body.is_read}",
        )
    )
    db.commit()
    db.refresh(row)
    return _serialize_contact(row)


@router.post("/api/contact/{message_id}/retry-email")
def retry_contact_email(
    message_id: int,
    db: Session = Depends(get_db),
    admin: User = Depends(require_roles("administrator")),
) -> dict:
    row = db.get(ContactMessage, message_id)
    if row is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Contact message not found")
    if row.email_status == "sent":
        return _serialize_contact(row)

    result = send_contact_notification(row)
    row.email_status = result.status
    row.email_provider_id = result.provider_id
    row.email_error = result.error[:500] if result.error else ""
    if result.status == "sent":
        row.email_sent_at = _utc_now()
    row.updated_at = _utc_now()
    db.add(
        AuditLog(
            at=_utc_now(),
            actor=admin.email,
            action="contact_retry_email",
            target=f"contact:{message_id}",
            detail=f"email_status={row.email_status}",
        )
    )
    db.commit()
    db.refresh(row)
    return _serialize_contact(row)


@router.delete("/api/contact/{message_id}")
def delete_contact(
    message_id: int,
    db: Session = Depends(get_db),
    admin: User = Depends(require_roles("administrator")),
) -> dict:
    row = db.get(ContactMessage, message_id)
    if row is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Contact message not found")
    db.delete(row)
    db.add(
        AuditLog(
            at=_utc_now(),
            actor=admin.email,
            action="contact_delete",
            target=f"contact:{message_id}",
            detail=f"Deleted message from {row.email}",
        )
    )
    db.commit()
    return {"ok": True, "deleted_id": message_id}
