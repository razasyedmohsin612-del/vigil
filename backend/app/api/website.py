"""Website contact form endpoints."""
from __future__ import annotations

import datetime as dt

from fastapi import APIRouter, Depends, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import require_roles
from app.models import ContactMessage, User
from app.schemas import ContactIn

router = APIRouter(tags=["website"])


def _utc_now() -> dt.datetime:
    return dt.datetime.now(dt.timezone.utc).replace(tzinfo=None)


@router.post("/api/contact", status_code=status.HTTP_201_CREATED)
def contact(body: ContactIn, db: Session = Depends(get_db)) -> dict:
    db.add(
        ContactMessage(
            name=body.name.strip(),
            email=str(body.email),
            company=body.company.strip(),
            subject=body.subject.strip(),
            message=body.message.strip(),
            at=_utc_now(),
        )
    )
    db.commit()
    return {"ok": True, "message": "Thanks, we will reply by email."}


@router.get("/api/contact")
def list_contact(
    db: Session = Depends(get_db),
    _: User = Depends(require_roles("administrator")),
) -> list[dict]:
    rows = db.scalars(select(ContactMessage).order_by(ContactMessage.id.desc()).limit(200))
    return [
        {
            "id": r.id,
            "at": r.at.isoformat(),
            "name": r.name,
            "email": r.email,
            "company": r.company,
            "subject": r.subject,
            "message": r.message,
        }
        for r in rows
    ]
