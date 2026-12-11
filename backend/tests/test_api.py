import datetime as dt

import pytest
from fastapi.testclient import TestClient

from app.core.security import hash_password
from app.db import Base, SessionLocal, engine
from app.main import app
from app.models import Organization, User


@pytest.fixture(scope="module")
def client():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        org = Organization(name="VIGIL Test Org", slug="test-org")
        db.add(org)
        db.flush()
        admin = User(
            organization_id=org.id,
            email="admin@example.com",
            full_name="Test Admin",
            password_hash=hash_password("AdminPass123456!"),
            role="administrator",
            is_active=True,
        )
        db.add(admin)
        db.commit()
    finally:
        db.close()

    with TestClient(app) as c:
        r = c.post("/api/auth/login", json={"email": "admin@example.com", "password": "AdminPass123456!"})
        assert r.status_code == 200, r.text
        yield c


def _event(ts: dt.datetime, user="U900", dept="Engineering", **kw) -> dict:
    base = {"timestamp": ts.isoformat(), "user_id": user, "department": dept, "role": "Engineer",
            "event_type": "logon", "device_id": "DEV-A", "resource": "", "sensitivity": "",
            "size_mb": 0, "file_ext": ""}
    base.update(kw)
    return base


def _normal_history(start: dt.date, days: int) -> list[dict]:
    out = []
    for d in range(days):
        day = start + dt.timedelta(days=d)
        at = dt.datetime.combine(day, dt.time(9, 0))
        out.append(_event(at))
        out.append(_event(at.replace(hour=10), event_type="download", resource="WIKI", size_mb=12))
        out.append(_event(at.replace(hour=11), event_type="file_access", resource="WIKI", sensitivity="normal"))
    return out


def test_health_and_stats(client):
    assert client.get("/api/health").json()["status"] == "ok"
    body = client.get("/api/stats").json()
    assert {"events", "user_days", "alerts_by_status"} <= body.keys()


def test_insider_day_raises_an_alert_with_reasons(client):
    start = dt.date(2026, 10, 1)
    events = _normal_history(start, 8)
    night = dt.datetime.combine(start + dt.timedelta(days=8), dt.time(23, 30))
    events.append(_event(night, device="DEV-UNK"))
    for i in range(5):
        events.append(_event(night.replace(minute=i), event_type="file_access",
                             resource="HR-DB", sensitivity="sensitive"))
    events.append(_event(night, event_type="download", resource="HR-DB", size_mb=800))
    events.append(_event(night, event_type="external_transfer", resource="CLOUD-EXT", size_mb=200))

    r = client.post("/api/events", json={"events": events})
    assert r.status_code == 201, r.text
    assert r.json()["alerts_created"] >= 1

    alerts = client.get("/api/alerts", params={"status": "open"}).json()
    mine = [a for a in alerts if a["user_id"] == "U900"]
    assert mine, "insider day should raise an alert"
    alert = mine[0]
    assert alert["severity"] in {"high", "critical"}
    messages = " ".join(x["message"] for x in alert["reasons"])
    assert "outside" in messages and "external destination" in messages


def test_review_is_recorded_and_audited(client):
    alerts = client.get("/api/alerts").json()
    alert_id = alerts[0]["id"]
    r = client.post(f"/api/alerts/{alert_id}/review",
                    json={"decision": "escalated", "analyst": "Spoofed Name", "notes": "Call HR"})
    assert r.status_code == 200
    assert r.json()["status"] == "escalated"
    assert r.json()["reviewed_by"] == "admin@example.com"
    log = client.get("/api/audit").json()
    assert any(entry["action"] == "alert_reviewed" and entry["actor"] == "admin@example.com" for entry in log)


def test_reviewed_alert_keeps_decision_on_rescore(client):
    alert_id = client.get("/api/alerts", params={"status": "escalated"}).json()[0]["id"]
    client.post("/api/events", json={"events": _normal_history(dt.date(2026, 10, 20), 1)})
    assert client.get(f"/api/alerts/{alert_id}").json()["status"] == "escalated"


def test_export_csv_and_json(client):
    csv_resp = client.get("/api/export/alerts", params={"format": "csv"})
    assert csv_resp.status_code == 200 and "risk_score" in csv_resp.text
    json_resp = client.get("/api/export/alerts", params={"format": "json"})
    assert json_resp.status_code == 200 and isinstance(json_resp.json(), list)


def test_validation_rejects_bad_events(client):
    bad = {"events": [{"timestamp": "not-a-date", "user_id": "U1", "event_type": "logon"}]}
    assert client.post("/api/events", json=bad).status_code == 422
    unknown = {"events": [_event(dt.datetime(2026, 10, 1, 9), event_type="hack_the_planet")]}
    assert client.post("/api/events", json=unknown).status_code == 422


def test_contact_form_stores_message(client):
    ok = client.post("/api/contact", json={"name": "Ali Khan", "email": "ali@example.com",
                                            "company": "Demo Ltd", "message": "We want a demo of VIGIL."})
    assert ok.status_code == 201
    bad = client.post("/api/contact", json={"name": "A", "email": "nope", "message": "short"})
    assert bad.status_code == 422


def test_evaluation_endpoint_serves_saved_results(client):
    r = client.get("/api/evaluation")
    if r.status_code == 404:
        pytest.skip("run `python -m app.cli init-demo` first")
    assert "at_threshold" in r.json()
