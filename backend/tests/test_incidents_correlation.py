import datetime as dt

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from app.core.security import hash_password
from app.db import Base, SessionLocal, engine
from app.main import app
from app.models import Alert, AuditLog, Event, Incident, Organization, User


@pytest.fixture()
def inc_env():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        org = Organization(name="VIGIL Incident Org", slug="inc-org")
        db.add(org)
        db.flush()

        db.add_all([
            User(
                organization_id=org.id,
                email="admin.inc@example.com",
                full_name="Inc Admin",
                password_hash=hash_password("AdminSecret1234!"),
                role="administrator",
                is_active=True,
            ),
            User(
                organization_id=org.id,
                email="analyst.inc@example.com",
                full_name="Inc Analyst",
                password_hash=hash_password("AnalystSecret1234!"),
                role="security_analyst",
                is_active=True,
            ),
            User(
                organization_id=org.id,
                email="emp.inc@example.com",
                full_name="Inc Employee",
                password_hash=hash_password("EmployeeSecret1234!"),
                role="employee",
                is_active=True,
            ),
        ])

        # Seed two alerts for U700 within 1 day on shared device MAC-700 (mixed origins)
        # and one unrelated alert for U800 on DEV-800.
        d1 = dt.date(2026, 12, 1)
        d2 = dt.date(2026, 12, 2)
        db.add_all([
            Event(
                timestamp=dt.datetime.combine(d1, dt.time(23, 10)),
                user_id="U700", department="Finance", role="Analyst",
                event_type="download", device_id="MAC-700", resource="HR-DB",
                sensitivity="sensitive", size_mb=700, origin="simulated",
            ),
            Event(
                timestamp=dt.datetime.combine(d2, dt.time(10, 15)),
                user_id="U700", department="Finance", role="Analyst",
                event_type="file_rename", device_id="MAC-700", resource="doc.locked",
                file_ext=".locked", origin="endpoint_agent", external_event_id="ext-u700-1",
            ),
            Event(
                timestamp=dt.datetime.combine(d1, dt.time(22, 5)),
                user_id="U800", department="Sales", role="Rep",
                event_type="external_transfer", device_id="DEV-800", resource="CLOUD",
                size_mb=300, origin="simulated",
            ),
        ])

        db.add_all([
            Alert(
                user_id="U700", department="Finance", day=d1,
                risk_score=75.0, severity="high", status="open",
                reasons=[{"source": "rules", "rule": "bulk_download", "message": "Bulk download"}],
            ),
            Alert(
                user_id="U700", department="Finance", day=d2,
                risk_score=85.0, severity="critical", status="open",
                reasons=[{"source": "ransomguard", "rule": "suspicious_extension_burst", "message": "RansomGuard burst"}],
            ),
            Alert(
                user_id="U800", department="Sales", day=d1,
                risk_score=65.0, severity="high", status="open",
                reasons=[{"source": "rules", "rule": "external_transfer", "message": "External transfer"}],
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


def test_employee_cannot_access_incidents_or_correlation(inc_env: TestClient):
    _login(inc_env, "emp.inc@example.com", "EmployeeSecret1234!")
    assert inc_env.get("/api/incidents").status_code == 403
    assert inc_env.post("/api/incidents", json={"title": "Test"}).status_code == 403
    assert inc_env.post("/api/incidents/correlate").status_code == 403


def test_correlation_clusters_related_separates_unrelated_and_prevents_duplicates(inc_env: TestClient):
    _login(inc_env, "analyst.inc@example.com", "AnalystSecret1234!")

    # Run correlation twice -> second run must create 0 duplicates
    r1 = inc_env.post("/api/incidents/correlate")
    assert r1.status_code == 200
    assert r1.json()["incidents_created"] == 2
    assert r1.json()["alerts_linked"] == 3

    r2 = inc_env.post("/api/incidents/correlate")
    assert r2.status_code == 200
    assert r2.json()["incidents_created"] == 0
    assert r2.json()["alerts_linked"] == 0

    listed = inc_env.get("/api/incidents").json()
    assert listed["total"] == 2
    u700_inc = next(i for i in listed["items"] if i["subject_key"] == "U700")
    u800_inc = next(i for i in listed["items"] if i["subject_key"] == "U800")
    assert u700_inc["severity"] == "critical"
    assert u700_inc["detection_source"] == "mixed"
    assert u800_inc["detection_source"] == "simulated"

    detail = inc_env.get(f"/api/incidents/{u700_inc['id']}").json()
    assert len(detail["alerts"]) == 2
    assert detail["event_origins"] == {"simulated": 1, "endpoint_agent": 1}
    assert all("U700" in a["correlation_reason"] and "MAC-700" in a["correlation_reason"] for a in detail["alerts"])


def test_incident_lifecycle_notes_containment_and_audit(inc_env: TestClient):
    _login(inc_env, "analyst.inc@example.com", "AnalystSecret1234!")
    inc_env.post("/api/incidents/correlate")
    u700_id = next(i["id"] for i in inc_env.get("/api/incidents", params={"q": "U700"}).json()["items"])

    # Assign, change status, add investigation note
    upd = inc_env.patch(f"/api/incidents/{u700_id}", json={
        "status": "investigating",
        "assigned_to": "analyst.inc@example.com",
    })
    assert upd.status_code == 200
    assert upd.json()["status"] == "investigating"
    assert upd.json()["assigned_to"] == "analyst.inc@example.com"

    note = inc_env.post(f"/api/incidents/{u700_id}/notes", json={
        "note_type": "finding",
        "content": "Verified mixed simulated + macOS endpoint_agent activity on MAC-700.",
    })
    assert note.status_code == 201
    assert note.json()["author"] == "analyst.inc@example.com"

    # Request and approve containment linked to incident
    req_c = inc_env.post(f"/api/incidents/{u700_id}/containment", json={
        "action_type": "isolate_folder",
        "notes": "Isolate Finance folder pending review",
    })
    assert req_c.status_code == 201
    cid = req_c.json()["id"]

    dec = inc_env.post(f"/api/ransomguard/containment/{cid}/decide", json={
        "decision": "approved",
        "notes": "Approved by SOC analyst",
    })
    assert dec.status_code == 200

    # Close and reopen incident
    closed = inc_env.patch(f"/api/incidents/{u700_id}", json={
        "status": "closed",
        "resolution_summary": "Contained and verified clean.",
    })
    assert closed.status_code == 200 and closed.json()["closed_at"] is not None

    reopened = inc_env.patch(f"/api/incidents/{u700_id}", json={"status": "investigating"})
    assert reopened.status_code == 200 and reopened.json()["closed_at"] is None

    # Verify timeline and unlink/relink alert
    detail = inc_env.get(f"/api/incidents/{u700_id}").json()
    assert len(detail["notes"]) == 1
    assert len(detail["containments"]) == 1 and detail["containments"][0]["status"] == "approved"
    assert len(detail["timeline"]) >= 4

    aid = detail["alerts"][0]["id"]
    assert inc_env.post(f"/api/incidents/{u700_id}/alerts", json={"alert_id": aid, "action": "unlink"}).status_code == 200
    assert len(inc_env.get(f"/api/incidents/{u700_id}").json()["alerts"]) == 1

    # Audit log actor integrity
    db = SessionLocal()
    try:
        actions = [a.action for a in db.scalars(select(AuditLog)).all()]
        assert "correlation_executed" in actions
        assert "incident_updated" in actions
        assert "investigation_note_added" in actions
        assert "containment_requested" in actions
        assert "containment_decided" in actions
        assert all(a.actor == "analyst.inc@example.com" for a in db.scalars(select(AuditLog)).all())
    finally:
        db.close()
