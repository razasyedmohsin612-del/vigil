import datetime as dt
import json
import uuid
from pathlib import Path
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from app.core.security import hash_password
from app.db import Base, SessionLocal, engine
from app.main import app
from app.models import Organization, Subject, User
from app.modules.auth import router as auth_router
from app.modules.copilot import service as copilot_service


@pytest.fixture()
def e2e_client():
    auth_router._FAILED_LOGINS.clear()
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        org = Organization(name="VIGIL Expo Org", slug="expo-org")
        db.add(org)
        db.flush()
        subj = Subject(
            organization_id=org.id,
            subject_key="U950",
            display_name="Expo Subject",
            department="Engineering",
            role="Engineer",
            is_synthetic=False,
        )
        db.add(subj)
        db.flush()
        db.add(
            User(
                organization_id=org.id,
                email="admin.expo@example.com",
                full_name="Expo Admin",
                password_hash=hash_password("AdminExpoSecret12!"),
                role="administrator",
                is_active=True,
            )
        )
        db.commit()
    finally:
        db.close()

    with TestClient(app) as c:
        yield c


def _login(client: TestClient, email: str, password: str):
    return client.post("/api/auth/login", json={"email": email, "password": password})


def test_security_headers_spa_serving_and_login_rate_limit(e2e_client: TestClient):
    # Security headers & SPA routes
    home = e2e_client.get("/")
    assert home.status_code == 200
    assert home.headers.get("x-content-type-options") == "nosniff"
    assert home.headers.get("x-frame-options") == "DENY"
    assert home.headers.get("referrer-policy") == "strict-origin-when-cross-origin"

    assert e2e_client.get("/login").status_code == 200
    assert e2e_client.get("/app/overview").status_code == 200
    assert e2e_client.get("/api/nonexistent").status_code == 404

    # Login brute-force throttling (10 failed attempts -> 429 on 11th)
    for _ in range(10):
        r = _login(e2e_client, "admin.expo@example.com", "WrongPassword123!")
        assert r.status_code == 401
        assert r.headers.get("cache-control") == "no-store"

    throttled = _login(e2e_client, "admin.expo@example.com", "WrongPassword123!")
    assert throttled.status_code == 429


def test_full_expo_end_to_end_workflow(e2e_client: TestClient, tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    # 1. Admin logs in and provisions Analyst + Employee + macOS Agent + Protected Folder
    assert _login(e2e_client, "admin.expo@example.com", "AdminExpoSecret12!").status_code == 200

    assert e2e_client.post("/api/users", json={
        "email": "analyst.expo@example.com",
        "full_name": "Expo Analyst",
        "password": "AnalystExpoSecret12!",
        "role": "security_analyst",
    }).status_code == 201

    assert e2e_client.post("/api/users", json={
        "email": "emp.expo@example.com",
        "full_name": "Expo Employee",
        "password": "EmpExpoSecret12!",
        "role": "employee",
    }).status_code == 201

    folder = tmp_path / "expo_protected"
    folder.mkdir()
    assert e2e_client.post("/api/protected-folders", json={"path": str(folder)}).status_code == 201

    reg = e2e_client.post("/api/agents/register", json={
        "device_key": "MAC-EXPO-1", "hostname": "expo-mbp", "os_name": "macOS", "os_version": "15.2"
    })
    assert reg.status_code == 201
    agent_headers = {"X-Device-Key": "MAC-EXPO-1", "X-Agent-Key": reg.json()["api_key"]}

    # 2. Agent ingests RansomGuard burst (endpoint_agent origin)
    now = dt.datetime(2026, 12, 11, 16, 0, 0)
    burst = [
        {
            "timestamp": (now + dt.timedelta(seconds=i)).isoformat(),
            "user_id": "U950",
            "department": "Engineering",
            "role": "Engineer",
            "event_type": "file_rename",
            "device_id": "MAC-EXPO-1",
            "resource": f"secret_{i}.locked",
            "size_mb": 0.2,
            "file_ext": ".locked",
            "external_event_id": str(uuid.uuid4()),
        }
        for i in range(10)
    ]
    ing = e2e_client.post("/api/agent/events", json={"events": burst}, headers=agent_headers)
    assert ing.status_code == 201
    assert ing.json()["ransomguard"]["triggered"] is True

    # 3. Analyst logs in, correlates incident, adds note, runs mocked Copilot, approves containment, runs PQC
    assert _login(e2e_client, "analyst.expo@example.com", "AnalystExpoSecret12!").status_code == 200
    corr = e2e_client.post("/api/incidents/correlate")
    assert corr.status_code == 200 and corr.json()["incidents_created"] == 1

    inc_id = e2e_client.get("/api/incidents").json()["items"][0]["id"]
    assert e2e_client.post(f"/api/incidents/{inc_id}/notes", json={
        "note_type": "finding", "content": "Verified RansomGuard burst on MAC-EXPO-1"
    }).status_code == 201

    req_c = e2e_client.post(f"/api/incidents/{inc_id}/containment", json={
        "action_type": "isolate_folder", "notes": "Expo containment"
    })
    assert req_c.status_code == 201
    assert e2e_client.post(f"/api/ransomguard/containment/{req_c.json()['id']}/decide", json={
        "decision": "approved", "notes": "Approved"
    }).status_code == 200

    mock_payload = json.dumps({
        "summary": "MAC-EXPO-1 experienced 10 rapid .locked renames.",
        "observed_facts": ["10 file_rename events on MAC-EXPO-1"],
        "ai_interpretations": ["Consistent with ransomware encryption behavior."],
        "recommended_steps": ["Confirm folder isolation"],
        "suggested_containment": ["isolate_folder"],
        "uncertainty_note": "Single host affected.",
    })

    class _MockOpenAI:
        def __init__(self, **kwargs):
            self.chat = SimpleNamespace(completions=SimpleNamespace(create=lambda **kw: SimpleNamespace(
                choices=[SimpleNamespace(message=SimpleNamespace(content=mock_payload))]
            )))

    monkeypatch.setattr(copilot_service, "OPENAI_API_KEY", "sk-mock")
    monkeypatch.setattr(copilot_service, "OpenAI", _MockOpenAI)
    ai = e2e_client.post(f"/api/copilot/incidents/{inc_id}/analyze", json={"prompt": "Summarize"})
    assert ai.status_code == 200 and ai.json()["status"] == "completed"

    # PQC demo
    k = e2e_client.post("/api/pqc/keys/generate", json={"algorithm": "ML-KEM-768", "label": "expo-kem"})
    assert k.status_code == 201 and "private_key_b64" not in k.json()
    assert e2e_client.post("/api/pqc/kem/demonstrate", json={"key_id": k.json()["id"]}).json()["shared_secret_match"] is True

    # 4. Employee isolation check
    assert _login(e2e_client, "emp.expo@example.com", "EmpExpoSecret12!").status_code == 200
    assert e2e_client.get("/api/employee/me").status_code == 200
    for restricted in ["/api/incidents", "/api/alerts", "/api/users", "/api/pqc/keys"]:
        assert e2e_client.get(restricted).status_code == 403
