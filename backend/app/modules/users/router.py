"""Administrator user/organization/device management and employee self-service routes."""
from __future__ import annotations

import datetime as dt

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import hash_password, require_roles
from app.models import AuditLog, Device, Organization, Subject, User
from app.schemas import DeviceCreateIn, OrganizationUpdateIn, UserCreateIn, UserOut, UserUpdateIn

router = APIRouter(tags=["users"])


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


@router.get("/api/users", response_model=list[UserOut])
def list_users(
    db: Session = Depends(get_db),
    _: User = Depends(require_roles("administrator")),
) -> list[UserOut]:
    users = db.scalars(select(User).order_by(User.id)).all()
    return [_user_out(u) for u in users]


@router.post("/api/users", response_model=UserOut, status_code=status.HTTP_201_CREATED)
def create_user(
    body: UserCreateIn,
    db: Session = Depends(get_db),
    admin: User = Depends(require_roles("administrator")),
) -> UserOut:
    email = body.email.strip().lower()
    existing = db.scalar(select(User).where(func.lower(User.email) == email))
    if existing is not None:
        raise HTTPException(status.HTTP_409_CONFLICT, "A user with that email already exists")

    if body.subject_id is not None and db.get(Subject, body.subject_id) is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Subject not found")

    user = User(
        organization_id=admin.organization_id,
        subject_id=body.subject_id,
        email=email,
        full_name=body.full_name.strip(),
        password_hash=hash_password(body.password),
        role=body.role,
        is_active=True,
        created_at=_utc_now(),
        updated_at=_utc_now(),
    )
    db.add(user)
    db.flush()
    db.add(
        AuditLog(
            at=_utc_now(),
            actor=admin.email,
            action="user_created",
            target=f"user:{user.id}",
            detail=f"role={user.role}",
        )
    )
    db.commit()
    db.refresh(user)
    return _user_out(user)


@router.patch("/api/users/{user_id}", response_model=UserOut)
def update_user(
    user_id: int,
    body: UserUpdateIn,
    db: Session = Depends(get_db),
    admin: User = Depends(require_roles("administrator")),
) -> UserOut:
    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "User not found")

    if user.id == admin.id:
        if body.is_active is False:
            raise HTTPException(status.HTTP_400_BAD_REQUEST, "Cannot deactivate your own account")
        if body.role is not None and body.role != "administrator":
            raise HTTPException(status.HTTP_400_BAD_REQUEST, "Cannot demote your own administrator role")

    changes: list[str] = []
    if body.role is not None and body.role != user.role:
        user.role = body.role
        changes.append(f"role={body.role}")
    if body.is_active is not None and body.is_active != user.is_active:
        user.is_active = body.is_active
        changes.append(f"is_active={body.is_active}")
    if body.full_name is not None:
        user.full_name = body.full_name.strip()
        changes.append("full_name_updated")
    if body.subject_id is not None:
        if db.get(Subject, body.subject_id) is None:
            raise HTTPException(status.HTTP_404_NOT_FOUND, "Subject not found")
        user.subject_id = body.subject_id
        changes.append(f"subject_id={body.subject_id}")

    user.updated_at = _utc_now()
    db.add(
        AuditLog(
            at=_utc_now(),
            actor=admin.email,
            action="user_updated",
            target=f"user:{user.id}",
            detail=", ".join(changes) if changes else "no_change",
        )
    )
    db.commit()
    db.refresh(user)
    return _user_out(user)


@router.get("/api/organization")
def get_organization(
    db: Session = Depends(get_db),
    admin: User = Depends(require_roles("administrator")),
) -> dict:
    org = db.get(Organization, admin.organization_id)
    if org is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Organization not found")
    return {"id": org.id, "name": org.name, "slug": org.slug, "created_at": org.created_at.isoformat()}


@router.patch("/api/organization")
def update_organization(
    body: OrganizationUpdateIn,
    db: Session = Depends(get_db),
    admin: User = Depends(require_roles("administrator")),
) -> dict:
    org = db.get(Organization, admin.organization_id)
    if org is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Organization not found")
    org.name = body.name.strip()
    db.add(
        AuditLog(
            at=_utc_now(),
            actor=admin.email,
            action="organization_updated",
            target=f"org:{org.id}",
            detail=org.name,
        )
    )
    db.commit()
    return {"id": org.id, "name": org.name, "slug": org.slug, "created_at": org.created_at.isoformat()}


@router.get("/api/devices")
def list_devices(
    db: Session = Depends(get_db),
    _: User = Depends(require_roles("administrator")),
) -> list[dict]:
    devices = db.scalars(select(Device).order_by(Device.id)).all()
    return [
        {
            "id": d.id,
            "device_key": d.device_key,
            "hostname": d.hostname,
            "os_name": d.os_name,
            "os_version": d.os_version,
            "subject_id": d.subject_id,
            "created_at": d.created_at.isoformat(),
        }
        for d in devices
    ]


@router.post("/api/devices", status_code=status.HTTP_201_CREATED)
def create_device(
    body: DeviceCreateIn,
    db: Session = Depends(get_db),
    admin: User = Depends(require_roles("administrator")),
) -> dict:
    existing = db.scalar(select(Device).where(Device.device_key == body.device_key.strip()))
    if existing is not None:
        raise HTTPException(status.HTTP_409_CONFLICT, "Device key already exists")
    if body.subject_id is not None and db.get(Subject, body.subject_id) is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Subject not found")

    dev = Device(
        organization_id=admin.organization_id,
        subject_id=body.subject_id,
        device_key=body.device_key.strip(),
        hostname=body.hostname.strip(),
        os_name=body.os_name.strip(),
        os_version=body.os_version.strip(),
        created_at=_utc_now(),
    )
    db.add(dev)
    db.flush()
    db.add(
        AuditLog(
            at=_utc_now(),
            actor=admin.email,
            action="device_created",
            target=f"device:{dev.id}",
            detail=dev.device_key,
        )
    )
    db.commit()
    return {
        "id": dev.id,
        "device_key": dev.device_key,
        "hostname": dev.hostname,
        "os_name": dev.os_name,
        "os_version": dev.os_version,
        "subject_id": dev.subject_id,
        "created_at": dev.created_at.isoformat(),
    }


@router.get("/api/employee/me")
def employee_self_view(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("employee", "security_analyst", "administrator")),
) -> dict:
    """Return only the authenticated user's own account and linked subject/device info."""
    subject_info = None
    devices_info: list[dict] = []
    if current_user.subject_id is not None:
        subj = db.get(Subject, current_user.subject_id)
        if subj is not None:
            subject_info = {
                "subject_key": subj.subject_key,
                "display_name": subj.display_name,
                "department": subj.department,
                "role": subj.role,
            }
            devs = db.scalars(select(Device).where(Device.subject_id == subj.id).order_by(Device.id)).all()
            devices_info = [
                {
                    "device_key": d.device_key,
                    "hostname": d.hostname,
                    "os_name": d.os_name,
                    "os_version": d.os_version,
                }
                for d in devs
            ]

    return {
        "account": {
            "id": current_user.id,
            "email": current_user.email,
            "full_name": current_user.full_name,
            "role": current_user.role,
        },
        "subject": subject_info,
        "devices": devices_info,
    }
