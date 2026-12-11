import datetime as dt
import sys
import uuid
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

# Make agent package importable for unit/integration testing
_AGENT_DIR = Path(__file__).resolve().parent.parent.parent / "agent"
if str(_AGENT_DIR) not in sys.path:
    sys.path.insert(0, str(_AGENT_DIR))

from vigil_agent.config import AgentConfig  # noqa: E402
from vigil_agent.monitor import FolderMonitor  # noqa: E402
from vigil_agent.runner import AgentRunner  # noqa: E402

from app.core.security import hash_password  # noqa: E402
from app.db import Base, SessionLocal, engine  # noqa: E402
from app.main import app  # noqa: E402
from app.models import Alert, AuditLog, ContainmentAction, Event, Organization, Subject, User  # noqa: E402


@pytest.fixture()
def rg_env():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        org = Organization(name="VIGIL RG Org", slug="rg-org")
        db.add(org)
        db.flush()
        subj = Subject(
            organization_id=org.id,
            subject_key="U500",
            display_name="Mac Endpoint User",
            department="Engineering",
            role="Engineer",
            is_synthetic=False,
        )
        db.add(subj)
        db.flush()

        db.add_all([
            User(
                organization_id=org.id,
                email="admin.rg@example.com",
                full_name="RG Admin",
                password_hash=hash_password("AdminSecret1234!"),
                role="administrator",
                is_active=True,
            ),
            User(
                organization_id=org.id,
                email="analyst.rg@example.com",
                full_name="RG Analyst",
                password_hash=hash_password("AnalystSecret1234!"),
                role="security_analyst",
                is_active=True,
            ),
            User(
                organization_id=org.id,
                subject_id=subj.id,
                email="emp.rg@example.com",
                full_name="RG Employee",
                password_hash=hash_password("EmployeeSecret1234!"),
                role="employee",
                is_active=True,
            ),
        ])
        db.commit()
    finally:
        db.close()

    with TestClient(app) as c:
        yield c


def _login(client: TestClient, email: str, password: str):
    r = client.post("/api/auth/login", json={"email": email, "password": password})
    assert r.status_code == 200, r.text


def test_protected_folders_validation_and_rbac(rg_env: TestClient):
    _login(rg_env, "emp.rg@example.com", "EmployeeSecret1234!")
    assert rg_env.get("/api/protected-folders").status_code == 403
    assert rg_env.post("/api/protected-folders", json={"path": "/tmp/safe_docs"}).status_code == 403

    _login(rg_env, "analyst.rg@example.com", "AnalystSecret1234!")
    assert rg_env.get("/api/protected-folders").status_code == 200
    assert rg_env.post("/api/protected-folders", json={"path": "/tmp/safe_docs"}).status_code == 403

    _login(rg_env, "admin.rg@example.com", "AdminSecret1234!")
    # Reject root / system / relative paths
    assert rg_env.post("/api/protected-folders", json={"path": "/"}).status_code == 422
    assert rg_env.post("/api/protected-folders", json={"path": "/System"}).status_code == 422
    assert rg_env.post("/api/protected-folders", json={"path": "relative/path"}).status_code == 422

    ok = rg_env.post("/api/protected-folders", json={"path": "/tmp/vigil_docs"})
    assert ok.status_code == 201
    fid = ok.json()["id"]
    assert len(rg_env.get("/api/protected-folders").json()) == 1

    assert rg_env.delete(f"/api/protected-folders/{fid}").status_code == 200
    assert len(rg_env.get("/api/protected-folders").json()) == 0


def test_agent_registration_auth_config_heartbeat_and_rbac(rg_env: TestClient):
    # Non-admin cannot register agents
    _login(rg_env, "analyst.rg@example.com", "AnalystSecret1234!")
    assert rg_env.post("/api/agents/register", json={"device_key": "MAC-500"}).status_code == 403

    _login(rg_env, "admin.rg@example.com", "AdminSecret1234!")
    assert rg_env.post("/api/protected-folders", json={"path": "/tmp/vigil_watched"}).status_code == 201
    reg = rg_env.post("/api/agents/register", json={
        "device_key": "MAC-500", "hostname": "macbook-500", "os_name": "macOS", "os_version": "15.2"
    })
    assert reg.status_code == 201
    api_key = reg.json()["api_key"]

    # Unauthenticated or wrong agent key rejected
    assert rg_env.get("/api/agent/config").status_code == 401
    assert rg_env.get("/api/agent/config", headers={"X-Device-Key": "MAC-500", "X-Agent-Key": "wrong"}).status_code == 401

    headers = {"X-Device-Key": "MAC-500", "X-Agent-Key": api_key}
    cfg = rg_env.get("/api/agent/config", headers=headers)
    assert cfg.status_code == 200
    assert "/tmp/vigil_watched" in cfg.json()["protected_folders"]

    hb = rg_env.post("/api/agent/heartbeat", json={"agent_version": "1.0.0"}, headers=headers)
    assert hb.status_code == 200 and hb.json()["status"] == "online"

    agents = rg_env.get("/api/agents").json()
    assert agents[0]["device_key"] == "MAC-500" and agents[0]["status"] == "online"


def test_duplicate_prevention_origin_separation_and_ransomguard(rg_env: TestClient):
    _login(rg_env, "admin.rg@example.com", "AdminSecret1234!")
    reg = rg_env.post("/api/agents/register", json={"device_key": "MAC-600"})
    headers = {"X-Device-Key": "MAC-600", "X-Agent-Key": reg.json()["api_key"]}

    # Benign legitimate file edit: should NOT trigger RansomGuard
    ev_id = str(uuid.uuid4())
    now = dt.datetime(2026, 12, 11, 14, 0, 0)
    benign = [{
        "timestamp": now.isoformat(),
        "user_id": "U500",
        "department": "Engineering",
        "role": "Engineer",
        "event_type": "file_modify",
        "device_id": "MAC-600",
        "resource": "notes.txt",
        "size_mb": 0.01,
        "file_ext": ".txt",
        "external_event_id": ev_id,
    }]
    r1 = rg_env.post("/api/agent/events", json={"events": benign}, headers=headers)
    assert r1.status_code == 201
    assert r1.json()["ingested"] == 1
    assert r1.json()["origin"] == "endpoint_agent"
    assert r1.json()["ransomguard"]["triggered"] is False

    # Replay exact same external_event_id -> deduplicated
    r2 = rg_env.post("/api/agent/events", json={"events": benign}, headers=headers)
    assert r2.status_code == 201
    assert r2.json()["ingested"] == 0
    assert r2.json()["duplicates_skipped"] == 1

    # Ransomware burst: 10 rapid renames to .locked
    burst = [
        {
            "timestamp": (now + dt.timedelta(seconds=i)).isoformat(),
            "user_id": "U500",
            "department": "Engineering",
            "role": "Engineer",
            "event_type": "file_rename",
            "device_id": "MAC-600",
            "resource": f"doc_{i}.locked",
            "size_mb": 0.5,
            "file_ext": ".locked",
            "external_event_id": str(uuid.uuid4()),
        }
        for i in range(10)
    ]
    r_burst = rg_env.post("/api/agent/events", json={"events": burst}, headers=headers)
    assert r_burst.status_code == 201
    assert r_burst.json()["ransomguard"]["triggered"] is True
    assert r_burst.json()["ransomguard"]["risk_score"] >= 60

    # Analyst investigates and approves containment
    _login(rg_env, "analyst.rg@example.com", "AnalystSecret1234!")
    alerts = rg_env.get("/api/alerts").json()
    assert any(a["user_id"] == "U500" for a in alerts)
    alert_id = next(a["id"] for a in alerts if a["user_id"] == "U500")

    req_c = rg_env.post("/api/ransomguard/containment", json={
        "alert_id": alert_id, "action_type": "isolate_folder", "notes": "Isolate Engineering folder"
    })
    assert req_c.status_code == 201
    cid = req_c.json()["id"]
    assert req_c.json()["status"] == "pending_approval"

    dec = rg_env.post(f"/api/ransomguard/containment/{cid}/decide", json={
        "decision": "approved", "notes": "Approved by SOC"
    })
    assert dec.status_code == 200
    assert dec.json()["decided_by"] == "analyst.rg@example.com"

    # Employee cannot request or decide containment
    _login(rg_env, "emp.rg@example.com", "EmployeeSecret1234!")
    assert rg_env.post("/api/ransomguard/containment", json={
        "alert_id": alert_id, "action_type": "isolate_folder"
    }).status_code == 403

    db = SessionLocal()
    try:
        origins = set(db.scalars(select(Event.origin).where(Event.user_id == "U500")))
        assert origins == {"endpoint_agent"}
        ca = db.get(ContainmentAction, cid)
        assert ca is not None and ca.status == "approved"
    finally:
        db.close()


def test_macos_monitor_and_offline_queue_retry(tmp_path: Path):
    watched = tmp_path / "watched"
    watched.mkdir()
    f1 = watched / "existing.txt"
    f1.write_text("hello")

    monitor = FolderMonitor(subject_id="U500", device_key="MAC-700")
    # Baseline scan emits 0 events
    assert monitor.poll([str(watched)]) == []

    # Create, modify, rename, delete, and noise (.tmp)
    (watched / "ignore.tmp").write_text("noise")
    created = watched / "report.docx"
    created.write_text("v1")
    evs1 = monitor.poll([str(watched)])
    assert [e["event_type"] for e in evs1] == ["file_create"]

    created.write_text("v1-updated")
    evs2 = monitor.poll([str(watched)])
    assert [e["event_type"] for e in evs2] == ["file_modify"]

    renamed = watched / "report.docx.locked"
    created.rename(renamed)
    evs3 = monitor.poll([str(watched)])
    assert [e["event_type"] for e in evs3] == ["file_rename"]

    renamed.unlink()
    evs4 = monitor.poll([str(watched)])
    assert [e["event_type"] for e in evs4] == ["file_delete"]

    # Offline queue & retry via AgentRunner
    class _StubClient:
        def __init__(self):
            self.online = False
            self.received = []

        def fetch_config(self):
            if not self.online:
                raise ConnectionError("offline")
            return {"protected_folders": [str(watched)]}

        def heartbeat(self):
            if not self.online:
                raise ConnectionError("offline")
            return {"ok": True}

        def send_events(self, events):
            if not self.online:
                raise ConnectionError("offline")
            self.received.extend(events)
            return {"ingested": len(events)}

    stub = _StubClient()
    cfg = AgentConfig(
        server_url="http://127.0.0.1:8000",
        device_key="MAC-700",
        agent_key="k",
        subject_id="U500",
        queue_path=tmp_path / "queue.db",
    )
    runner = AgentRunner(cfg, client=stub)
    runner.protected_folders = [str(watched)]
    # Baseline poll
    runner.step()

    # Backend offline: create file -> queued locally
    (watched / "queued_doc.txt").write_text("offline data")
    res_off = runner.step()
    assert res_off["detected"] == 1
    assert res_off["flushed"] == 0
    assert res_off["queued"] == 1

    # Backend comes online: queued event flushes cleanly
    stub.online = True
    res_on = runner.step()
    assert res_on["flushed"] == 1
    assert res_on["queued"] == 0
    assert len(stub.received) == 1
    runner.queue.close()
