from __future__ import annotations

from types import SimpleNamespace

import httpx
import pytest
from fastapi.testclient import TestClient

from app.api import website as website_api
from app.core import config
from app.core.security import hash_password
from app.db import Base, SessionLocal, engine
from app.main import app
from app.models import ContactMessage, Organization, User
from app.modules.auth import router as auth_router
from app.services import email as email_service


@pytest.fixture()
def contact_client(monkeypatch: pytest.MonkeyPatch):
    auth_router._FAILED_LOGINS.clear()
    website_api._CONTACT_RATE.clear()
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)

    db = SessionLocal()
    try:
        org = Organization(name="VIGIL Contact Org", slug="contact-org")
        db.add(org)
        db.flush()
        for email, name, role in [
            ("admin.contact@example.com", "Admin User", "administrator"),
            ("analyst.contact@example.com", "Analyst User", "security_analyst"),
            ("emp.contact@example.com", "Employee User", "employee"),
        ]:
            db.add(
                User(
                    organization_id=org.id,
                    email=email,
                    full_name=name,
                    password_hash=hash_password("ContactTestSecret12!"),
                    role=role,
                    is_active=True,
                )
            )
        db.commit()
    finally:
        db.close()

    monkeypatch.setattr(config, "RESEND_API_KEY", "re_test_mock_key")
    monkeypatch.setattr(config, "EMAIL_FROM", "VIGIL Security <alerts@vigil.example.com>")
    monkeypatch.setattr(config, "CONTACT_NOTIFICATION_EMAIL", "mohsin32006@gmail.com")

    with TestClient(app) as c:
        yield c


def _login(c: TestClient, email: str):
    r = c.post("/api/auth/login", json={"email": email, "password": "ContactTestSecret12!"})
    assert r.status_code == 200


def test_public_contact_submission_validation_honeypot_and_resend(
    contact_client: TestClient, monkeypatch: pytest.MonkeyPatch
):
    sent_payloads: list[dict] = []

    def fake_post(url: str, *, headers: dict, json: dict, timeout: float):
        assert url == email_service.RESEND_EMAILS_URL
        assert headers["Authorization"] == "Bearer re_test_mock_key"
        sent_payloads.append(json)
        return SimpleNamespace(status_code=200, content=b'{"id":"re_msg_123"}', json=lambda: {"id": "re_msg_123"})

    monkeypatch.setattr(httpx, "post", fake_post)

    # Validation checks
    bad_email = contact_client.post(
        "/api/contact",
        json={"name": "Ali", "email": "not-an-email", "message": "Hello VIGIL team!"},
    )
    assert bad_email.status_code == 422

    empty_msg = contact_client.post(
        "/api/contact",
        json={"name": "A", "email": "ali@example.com", "message": "short"},
    )
    assert empty_msg.status_code == 422

    # Honeypot trap should silently skip persistence and email
    bot = contact_client.post(
        "/api/contact",
        json={
            "name": "Bot User",
            "email": "bot@example.com",
            "subject": "Spam",
            "message": "Buy cheap things right now!!",
            "website": "https://spam.example.com",
        },
    )
    assert bot.status_code == 201
    assert bot.json()["id"] is None
    assert len(sent_payloads) == 0

    # Valid submission with HTML characters to verify escaping
    ok = contact_client.post(
        "/api/contact",
        json={
            "name": "Jane <script>Doe",
            "email": "jane.doe@enterprise.com",
            "company": "Acme Corp",
            "subject": "SOC Deployment",
            "message": "We would like an enterprise walkthrough & architecture review.",
        },
    )
    assert ok.status_code == 201
    data = ok.json()
    assert data["ok"] is True
    assert data["id"] >= 1
    assert data["email_status"] == "sent"

    assert len(sent_payloads) == 1
    payload = sent_payloads[0]
    assert payload["to"] == ["mohsin32006@gmail.com"]
    assert payload["from"] == "VIGIL Security <alerts@vigil.example.com>"
    assert payload["reply_to"] == "jane.doe@enterprise.com"
    assert "&lt;script&gt;" in payload["html"]
    assert "<script>" not in payload["html"]
    assert "We would like an enterprise walkthrough" in payload["text"]


def test_contact_persists_on_resend_failure_and_supports_admin_inbox_workflow(
    contact_client: TestClient, monkeypatch: pytest.MonkeyPatch
):
    # 1. Simulate Resend API failure on initial submission
    def failing_post(url: str, *, headers: dict, json: dict, timeout: float):
        return SimpleNamespace(
            status_code=502,
            content=b'{"message":"Upstream gateway error"}',
            json=lambda: {"message": "Upstream gateway error"},
        )

    monkeypatch.setattr(httpx, "post", failing_post)
    sub = contact_client.post(
        "/api/contact",
        json={
            "name": "Omar Farooq",
            "email": "omar@bank.com",
            "subject": "Urgent Inquiry",
            "message": "Need details on RansomGuard deployment for macOS endpoints.",
        },
    )
    assert sub.status_code == 201
    msg_id = sub.json()["id"]
    assert sub.json()["email_status"] == "failed"

    # Verify DB persisted the message even though email failed
    db = SessionLocal()
    try:
        stored = db.get(ContactMessage, msg_id)
        assert stored is not None
        assert stored.email_status == "failed"
        assert "502" in stored.email_error
    finally:
        db.close()

    # 2. Unauthenticated, employee, and analyst must be rejected from inbox endpoints
    assert contact_client.get("/api/contact").status_code == 401
    assert contact_client.get("/api/contact/stats").status_code == 401

    _login(contact_client, "emp.contact@example.com")
    assert contact_client.get("/api/contact").status_code == 403
    assert contact_client.get("/api/contact/stats").status_code == 403
    assert contact_client.patch(f"/api/contact/{msg_id}/read", json={"is_read": True}).status_code == 403
    assert contact_client.delete(f"/api/contact/{msg_id}").status_code == 403

    _login(contact_client, "analyst.contact@example.com")
    assert contact_client.get("/api/contact").status_code == 403

    # 3. Administrator accesses inbox, stats, detail, read/unread, retry, and delete
    _login(contact_client, "admin.contact@example.com")

    st = contact_client.get("/api/contact/stats")
    assert st.status_code == 200
    assert st.json() == {"total": 1, "unread": 1, "read": 0, "email_failed": 1}

    lst = contact_client.get("/api/contact?q=Omar&read_status=unread")
    assert lst.status_code == 200
    assert lst.json()["total"] == 1
    assert lst.json()["items"][0]["id"] == msg_id

    detail = contact_client.get(f"/api/contact/{msg_id}")
    assert detail.status_code == 200
    assert detail.json()["email"] == "omar@bank.com"

    # Mark read and back to unread
    r_read = contact_client.patch(f"/api/contact/{msg_id}/read", json={"is_read": True})
    assert r_read.status_code == 200 and r_read.json()["is_read"] is True
    assert contact_client.get("/api/contact/stats").json()["read"] == 1

    r_unread = contact_client.patch(f"/api/contact/{msg_id}/read", json={"is_read": False})
    assert r_unread.status_code == 200 and r_unread.json()["is_read"] is False

    # Retry email (now succeeds) and ensure second retry does NOT send duplicate
    retry_calls = {"n": 0}

    def ok_post(url: str, *, headers: dict, json: dict, timeout: float):
        retry_calls["n"] += 1
        return SimpleNamespace(status_code=200, content=b'{"id":"re_retry_456"}', json=lambda: {"id": "re_retry_456"})

    monkeypatch.setattr(httpx, "post", ok_post)
    ret1 = contact_client.post(f"/api/contact/{msg_id}/retry-email")
    assert ret1.status_code == 200
    assert ret1.json()["email_status"] == "sent"
    assert ret1.json()["email_provider_id"] == "re_retry_456"
    assert retry_calls["n"] == 1

    ret2 = contact_client.post(f"/api/contact/{msg_id}/retry-email")
    assert ret2.status_code == 200
    assert retry_calls["n"] == 1  # No duplicate send

    # Delete message
    d_res = contact_client.delete(f"/api/contact/{msg_id}")
    assert d_res.status_code == 200 and d_res.json()["deleted_id"] == msg_id
    assert contact_client.get(f"/api/contact/{msg_id}").status_code == 404


def test_contact_rate_limiting(contact_client: TestClient, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(config, "RESEND_API_KEY", "")
    for i in range(5):
        r = contact_client.post(
            "/api/contact",
            json={
                "name": f"Visitor {i}",
                "email": f"v{i}@example.com",
                "message": "Testing rate limit protection on contact endpoint.",
            },
        )
        assert r.status_code == 201
    blocked = contact_client.post(
        "/api/contact",
        json={
            "name": "Visitor 6",
            "email": "v6@example.com",
            "message": "This sixth request should be rate limited.",
        },
    )
    assert blocked.status_code == 429
