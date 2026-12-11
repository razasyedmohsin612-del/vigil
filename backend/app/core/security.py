"""Authentication, Argon2id password hashing, HTTP-only session cookies, and RBAC."""
from __future__ import annotations

import datetime as dt
import hashlib
import hmac
import secrets
from collections.abc import Callable

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerifyMismatchError
from fastapi import Depends, Header, HTTPException, Request, Response, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import COOKIE_SECURE, SESSION_COOKIE_NAME, SESSION_TTL_MINUTES
from app.core.database import get_db
from app.models import Device, EndpointAgent, User, UserSession

_ph = PasswordHasher()


def _utc_now() -> dt.datetime:
    return dt.datetime.now(dt.timezone.utc).replace(tzinfo=None)


def hash_password(password: str) -> str:
    """Hash a plaintext password using Argon2id."""
    return _ph.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    """Verify a plaintext password against an Argon2id hash."""
    try:
        return _ph.verify(password_hash, password)
    except (VerifyMismatchError, InvalidHashError):
        return False


def generate_session_token() -> str:
    return secrets.token_urlsafe(32)


def hash_session_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def create_user_session(
    db: Session,
    user: User,
    *,
    user_agent: str = "",
    ip_address: str = "",
    ttl_minutes: int | None = None,
) -> tuple[str, UserSession]:
    """Create a new server-side session and return (raw_token, UserSession)."""
    raw_token = generate_session_token()
    now = _utc_now()
    ttl = SESSION_TTL_MINUTES if ttl_minutes is None else ttl_minutes
    sess = UserSession(
        user_id=user.id,
        token_hash=hash_session_token(raw_token),
        expires_at=now + dt.timedelta(minutes=ttl),
        created_at=now,
        user_agent=user_agent[:255],
        ip_address=ip_address[:64],
    )
    db.add(sess)
    return raw_token, sess


def revoke_session_token(db: Session, raw_token: str | None) -> User | None:
    """Revoke an active session by its raw cookie token, returning its User if found."""
    if not raw_token:
        return None
    th = hash_session_token(raw_token)
    sess = db.scalar(select(UserSession).where(UserSession.token_hash == th))
    if sess is None or sess.revoked_at is not None:
        return None
    sess.revoked_at = _utc_now()
    return db.get(User, sess.user_id)


def set_session_cookie(response: Response, raw_token: str) -> None:
    response.set_cookie(
        key=SESSION_COOKIE_NAME,
        value=raw_token,
        httponly=True,
        samesite="lax",
        secure=COOKIE_SECURE,
        path="/",
        max_age=SESSION_TTL_MINUTES * 60,
    )


def clear_session_cookie(response: Response) -> None:
    response.delete_cookie(
        key=SESSION_COOKIE_NAME,
        httponly=True,
        samesite="lax",
        secure=COOKIE_SECURE,
        path="/",
    )


def get_current_user(request: Request, db: Session = Depends(get_db)) -> User:
    """Resolve and validate the authenticated user from the HTTP-only session cookie."""
    raw_token = request.cookies.get(SESSION_COOKIE_NAME)
    if not raw_token:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Authentication required")

    th = hash_session_token(raw_token)
    sess = db.scalar(select(UserSession).where(UserSession.token_hash == th))
    now = _utc_now()
    if sess is None or sess.revoked_at is not None or sess.expires_at <= now:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Session expired or invalid")

    user = db.get(User, sess.user_id)
    if user is None or not user.is_active:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Account inactive or unavailable")

    return user


def require_roles(*allowed_roles: str) -> Callable[[User], User]:
    """Enforce backend role-based access control for the given roles."""
    allowed = set(allowed_roles)

    def _checker(current_user: User = Depends(get_current_user)) -> User:
        if current_user.role not in allowed:
            raise HTTPException(status.HTTP_403_FORBIDDEN, "Insufficient permissions")
        return current_user

    return _checker


def require_agent(
    x_device_key: str | None = Header(default=None),
    x_agent_key: str | None = Header(default=None),
    db: Session = Depends(get_db),
) -> tuple[Device, EndpointAgent]:
    """Authenticate a registered macOS endpoint agent via per-device credentials."""
    if not x_device_key or not x_agent_key:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Missing agent credentials")

    device = db.scalar(select(Device).where(Device.device_key == x_device_key.strip()))
    if device is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid agent credentials")

    agent = db.scalar(select(EndpointAgent).where(EndpointAgent.device_id == device.id))
    if agent is None or agent.status == "revoked":
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Agent inactive or revoked")

    presented_hash = hash_session_token(x_agent_key.strip())
    if not hmac.compare_digest(presented_hash, agent.api_key_hash):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid agent credentials")

    agent.last_seen_at = _utc_now()
    agent.status = "online"
    db.commit()
    return device, agent
