"""Endpoint agent registration, health monitoring, and protected folder management."""
from __future__ import annotations

import datetime as dt
import posixpath

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import generate_session_token, hash_session_token, require_agent, require_roles
from app.models import AuditLog, Device, EndpointAgent, ProtectedFolder, Subject, User

router = APIRouter(tags=["devices"])

# Never allow monitoring the entire disk or critical OS directories.
_FORBIDDEN_ROOTS = {
    "/", "/System", "/Library", "/usr", "/bin", "/sbin",
    "/etc", "/var", "/dev", "/proc", "/private", "/Applications",
}


def _utc_now() -> dt.datetime:
    return dt.datetime.now(dt.timezone.utc).replace(tzinfo=None)


def _validate_folder_path(raw_path: str) -> str:
    cleaned = posixpath.normpath(raw_path.strip())
    if not cleaned.startswith("/"):
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "Protected folder path must be absolute")
    if cleaned in _FORBIDDEN_ROOTS:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_ENTITY,
            f"Monitoring '{cleaned}' is not permitted; specify a targeted folder",
        )
    return cleaned


class AgentRegisterIn(BaseModel):
    device_key: str = Field(min_length=2, max_length=64)
    hostname: str = Field(default="", max_length=120)
    os_name: str = Field(default="macOS", max_length=64)
    os_version: str = Field(default="", max_length=64)
    agent_version: str = Field(default="1.0.0", max_length=32)
    subject_id: int | None = None


class HeartbeatIn(BaseModel):
    agent_version: str = Field(default="1.0.0", max_length=32)


class ProtectedFolderIn(BaseModel):
    path: str = Field(min_length=2, max_length=512)
    device_id: int | None = None


@router.post("/api/agents/register", status_code=status.HTTP_201_CREATED)
def register_agent(
    body: AgentRegisterIn,
    db: Session = Depends(get_db),
    admin: User = Depends(require_roles("administrator")),
) -> dict:
    """Register or re-key a macOS endpoint agent. Returns the plaintext api_key once."""
    if body.subject_id is not None and db.get(Subject, body.subject_id) is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Subject not found")

    dev_key = body.device_key.strip()
    device = db.scalar(select(Device).where(Device.device_key == dev_key))
    if device is None:
        device = Device(
            organization_id=admin.organization_id,
            subject_id=body.subject_id,
            device_key=dev_key,
            hostname=body.hostname.strip(),
            os_name=body.os_name.strip(),
            os_version=body.os_version.strip(),
            created_at=_utc_now(),
        )
        db.add(device)
        db.flush()
    else:
        if body.hostname:
            device.hostname = body.hostname.strip()
        if body.os_version:
            device.os_version = body.os_version.strip()
        if body.subject_id is not None:
            device.subject_id = body.subject_id

    raw_key = generate_session_token()
    key_hash = hash_session_token(raw_key)
    agent = db.scalar(select(EndpointAgent).where(EndpointAgent.device_id == device.id))
    if agent is None:
        agent = EndpointAgent(
            device_id=device.id,
            agent_version=body.agent_version.strip(),
            api_key_hash=key_hash,
            status="registered",
            created_at=_utc_now(),
        )
        db.add(agent)
    else:
        agent.agent_version = body.agent_version.strip()
        agent.api_key_hash = key_hash
        agent.status = "registered"

    db.add(
        AuditLog(
            at=_utc_now(),
            actor=admin.email,
            action="agent_registered",
            target=f"device:{device.device_key}",
            detail=f"agent_version={agent.agent_version}",
        )
    )
    db.commit()
    return {
        "device_id": device.id,
        "device_key": device.device_key,
        "agent_id": agent.id,
        "status": agent.status,
        "api_key": raw_key,
    }


@router.get("/api/agents")
def list_agents(
    db: Session = Depends(get_db),
    _: User = Depends(require_roles("administrator", "security_analyst")),
) -> list[dict]:
    rows = db.execute(select(EndpointAgent, Device).join(Device, EndpointAgent.device_id == Device.id)).all()
    cutoff = _utc_now() - dt.timedelta(minutes=5)
    out = []
    for agent, dev in rows:
        health = agent.status
        if agent.status != "revoked":
            if agent.last_seen_at and agent.last_seen_at >= cutoff:
                health = "online"
            elif agent.last_seen_at:
                health = "offline"
            else:
                health = "registered"
        out.append(
            {
                "agent_id": agent.id,
                "device_id": dev.id,
                "device_key": dev.device_key,
                "hostname": dev.hostname,
                "os_name": dev.os_name,
                "os_version": dev.os_version,
                "agent_version": agent.agent_version,
                "status": health,
                "last_seen_at": agent.last_seen_at.isoformat() if agent.last_seen_at else None,
            }
        )
    return out


@router.get("/api/protected-folders")
def list_protected_folders(
    db: Session = Depends(get_db),
    _: User = Depends(require_roles("administrator", "security_analyst")),
) -> list[dict]:
    rows = db.scalars(select(ProtectedFolder).where(ProtectedFolder.is_active.is_(True)).order_by(ProtectedFolder.id)).all()
    return [
        {
            "id": f.id,
            "device_id": f.device_id,
            "path": f.path,
            "is_active": f.is_active,
            "created_by": f.created_by,
            "created_at": f.created_at.isoformat(),
        }
        for f in rows
    ]


@router.post("/api/protected-folders", status_code=status.HTTP_201_CREATED)
def add_protected_folder(
    body: ProtectedFolderIn,
    db: Session = Depends(get_db),
    admin: User = Depends(require_roles("administrator")),
) -> dict:
    clean_path = _validate_folder_path(body.path)
    if body.device_id is not None and db.get(Device, body.device_id) is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Device not found")

    existing = db.scalar(
        select(ProtectedFolder).where(ProtectedFolder.device_id == body.device_id, ProtectedFolder.path == clean_path)
    )
    if existing is not None:
        existing.is_active = True
        folder = existing
    else:
        folder = ProtectedFolder(
            organization_id=admin.organization_id,
            device_id=body.device_id,
            path=clean_path,
            is_active=True,
            created_by=admin.email,
            created_at=_utc_now(),
        )
        db.add(folder)
        db.flush()

    db.add(
        AuditLog(
            at=_utc_now(),
            actor=admin.email,
            action="protected_folder_added",
            target=f"folder:{folder.id}",
            detail=clean_path,
        )
    )
    db.commit()
    return {
        "id": folder.id,
        "device_id": folder.device_id,
        "path": folder.path,
        "is_active": folder.is_active,
        "created_by": folder.created_by,
        "created_at": folder.created_at.isoformat(),
    }


@router.delete("/api/protected-folders/{folder_id}")
def remove_protected_folder(
    folder_id: int,
    db: Session = Depends(get_db),
    admin: User = Depends(require_roles("administrator")),
) -> dict:
    folder = db.get(ProtectedFolder, folder_id)
    if folder is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Protected folder not found")
    folder.is_active = False
    db.add(
        AuditLog(
            at=_utc_now(),
            actor=admin.email,
            action="protected_folder_removed",
            target=f"folder:{folder.id}",
            detail=folder.path,
        )
    )
    db.commit()
    return {"ok": True, "id": folder.id}


@router.get("/api/agent/config")
def get_agent_config(
    auth: tuple[Device, EndpointAgent] = Depends(require_agent),
    db: Session = Depends(get_db),
) -> dict:
    device, agent = auth
    folders = db.scalars(
        select(ProtectedFolder)
        .where(
            ProtectedFolder.is_active.is_(True),
            or_(ProtectedFolder.device_id == device.id, ProtectedFolder.device_id.is_(None)),
        )
        .order_by(ProtectedFolder.id)
    ).all()
    return {
        "device_key": device.device_key,
        "agent_status": agent.status,
        "protected_folders": [f.path for f in folders],
        "poll_interval_seconds": 5,
    }


@router.post("/api/agent/heartbeat")
def agent_heartbeat(
    body: HeartbeatIn,
    auth: tuple[Device, EndpointAgent] = Depends(require_agent),
    db: Session = Depends(get_db),
) -> dict:
    device, agent = auth
    agent.agent_version = body.agent_version.strip()
    agent.last_seen_at = _utc_now()
    agent.status = "online"
    db.commit()
    return {"ok": True, "device_key": device.device_key, "status": agent.status}
