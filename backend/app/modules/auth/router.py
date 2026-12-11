"""Authentication routes: login, logout, and current session identity."""
from __future__ import annotations

import datetime as dt
import time
from collections import defaultdict

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import SESSION_COOKIE_NAME
from app.core.database import get_db
from app.core.security import (
    clear_session_cookie,
    create_user_session,
    get_current_user,
    revoke_session_token,
    set_session_cookie,
    verify_password,
)
from app.models import AuditLog, User
from app.schemas import LoginIn, UserOut

router = APIRouter(prefix="/api/auth", tags=["auth"])

_FAILED_LOGINS: dict[str, list[float]] = defaultdict(list)
_MAX_FAILED_ATTEMPTS = 10
_WINDOW_SECONDS = 300.0


def _check_rate_limit(key: str) -> None:
    now = time.monotonic()
    recent = [t for t in _FAILED_LOGINS[key] if now - t < _WINDOW_SECONDS]
    _FAILED_LOGINS[key] = recent
    if len(recent) >= _MAX_FAILED_ATTEMPTS:
        raise HTTPException(status.HTTP_429_TOO_MANY_REQUESTS, "Too many failed login attempts. Try again later.")


def _record_failure(key: str) -> None:
    _FAILED_LOGINS[key].append(time.monotonic())


def _clear_failures(key: str) -> None:
    _FAILED_LOGINS.pop(key, None)


def _utc_now() -> dt.datetime:
    return dt.datetime.now(dt.timezone.utc).replace(tzinfo=None)


def _user_out(u: User) -> UserOut:
    return UserOut(
        id=u.id,
        organization_id=u.organization_id,
        subject_id=u.subject_id,
        email=u.email,
        full_name=u.full_name,
        role=u.role,
        is_active=u.is_active,
        created_at=u.created_at,
    )


@router.post("/login", response_model=UserOut)
def login(body: LoginIn, request: Request, response: Response, db: Session = Depends(get_db)) -> UserOut:
    email = body.email.strip().lower()
    ip = request.client.host if request.client else "unknown"
    rate_key = f"{ip}:{email}"
    _check_rate_limit(rate_key)

    user = db.scalar(select(User).where(func.lower(User.email) == email))
    if user is None or not user.is_active or not verify_password(body.password, user.password_hash):
        _record_failure(rate_key)
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid email or password")

    _clear_failures(rate_key)
    # Prevent session fixation by revoking any prior session token and issuing a fresh one.
    revoke_session_token(db, request.cookies.get(SESSION_COOKIE_NAME))
    ua = request.headers.get("user-agent", "")
    raw_token, _ = create_user_session(db, user, user_agent=ua, ip_address=ip)
    db.add(AuditLog(at=_utc_now(), actor=user.email, action="auth_login", target=f"user:{user.id}", detail=user.role))
    db.commit()

    set_session_cookie(response, raw_token)
    return _user_out(user)


@router.post("/logout")
def logout(request: Request, response: Response, db: Session = Depends(get_db)) -> dict:
    user = revoke_session_token(db, request.cookies.get(SESSION_COOKIE_NAME))
    if user is not None:
        db.add(AuditLog(at=_utc_now(), actor=user.email, action="auth_logout", target=f"user:{user.id}", detail=""))
    db.commit()
    clear_session_cookie(response)
    return {"ok": True}


@router.get("/me", response_model=UserOut)
def me(current_user: User = Depends(get_current_user)) -> UserOut:
    return _user_out(current_user)
