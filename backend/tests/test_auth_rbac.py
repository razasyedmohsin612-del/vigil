import datetime as dt

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from app.core.config import SESSION_COOKIE_NAME
from app.core.security import hash_password, hash_session_token, verify_password
from app.db import Base, SessionLocal, engine
from app.main import app
from app.models import AuditLog, Device, Organization, Subject, User, UserSession


@pytest.fixture()
def auth_env():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        org = Organization(name="VIGIL Auth Org", slug="auth-org")
        db.add(org)
        db.flush()

        subj = Subject(
            organization_id=org.id,
            subject_key="U100",
            display_name="Emp Subject",
            department="Engineering",
            role="Engineer",
            is_synthetic=False,
        )
        other_subj = Subject(
            organization_id=org.id,
            subject_key="U200",
            display_name="Other Subject",
            department="Finance",
            role="Accountant",
            is_synthetic=False,
        )
        db.add_all([subj, other_subj])
        db.flush()

        db.add(Device(organization_id=org.id, subject_id=subj.id, device_key="MAC-U100", hostname="emp-mac"))
        db.add(Device(organization_id=org.id, subject_id=other_subj.id, device_key="MAC-U200", hostname="other-mac"))

        users = [
            User(
                organization_id=org.id,
                email="admin@example.com",
                full_name="Admin User",
                password_hash=hash_password("AdminSecret1234!"),
                role="administrator",
                is_active=True,
            ),
            User(
                organization_id=org.id,
                email="analyst@example.com",
                full_name="Analyst User",
                password_hash=hash_password("AnalystSecret1234!"),
                role="security_analyst",
                is_active=True,
            ),
            User(
                organization_id=org.id,
                subject_id=subj.id,
                email="employee@example.com",
                full_name="Employee User",
                password_hash=hash_password("EmployeeSecret1234!"),
                role="employee",
                is_active=True,
            ),
        ]
        db.add_all(users)
        db.commit()
    finally:
        db.close()

    with TestClient(app) as c:
        yield c


def _login(client: TestClient, email: str, password: str):
    return client.post("/api/auth/login", json={"email": email, "password": password})


def test_argon2_password_hashing():
    hashed = hash_password("MyStrongPassword123!")
    assert hashed.startswith("$argon2")
    assert "MyStrongPassword123!" not in hashed
    assert verify_password("MyStrongPassword123!", hashed) is True
    assert verify_password("WrongPassword", hashed) is False


def test_unauthenticated_requests_fail_closed(auth_env: TestClient):
    protected_gets = [
        "/api/auth/me",
        "/api/stats",
        "/api/user-days",
        "/api/alerts",
        "/api/audit",
        "/api/export/alerts",
        "/api/evaluation",
        "/api/users",
        "/api/organization",
        "/api/devices",
        "/api/contact",
        "/api/employee/me",
    ]
    for path in protected_gets:
        assert auth_env.get(path).status_code == 401, f"{path} should require auth"

    assert auth_env.post("/api/events", json={"events": []}).status_code == 401
    assert auth_env.get("/api/health").status_code == 200
    assert auth_env.get("/login.html").status_code == 200


def test_login_cookie_flags_logout_and_session_fixation(auth_env: TestClient):
    bad = _login(auth_env, "analyst@example.com", "wrong-password")
    assert bad.status_code == 401

    r1 = _login(auth_env, "analyst@example.com", "AnalystSecret1234!")
    assert r1.status_code == 200
    set_cookie = r1.headers.get("set-cookie", "").lower()
    assert SESSION_COOKIE_NAME in set_cookie
    assert "httponly" in set_cookie
    assert "samesite=lax" in set_cookie

    tok1 = auth_env.cookies.get(SESSION_COOKIE_NAME)
    assert tok1
    assert auth_env.get("/api/auth/me").status_code == 200

    # Re-login must issue a fresh token and revoke the prior token (session fixation protection)
    r2 = _login(auth_env, "analyst@example.com", "AnalystSecret1234!")
    assert r2.status_code == 200
    tok2 = auth_env.cookies.get(SESSION_COOKIE_NAME)
    assert tok2 and tok2 != tok1

    db = SessionLocal()
    try:
        s1 = db.scalar(select(UserSession).where(UserSession.token_hash == hash_session_token(tok1)))
        assert s1 is not None and s1.revoked_at is not None
    finally:
        db.close()

    # Logout revokes current session and clears cookie
    out = auth_env.post("/api/auth/logout")
    assert out.status_code == 200
    assert auth_env.get("/api/auth/me").status_code == 401


def test_expired_session_rejected(auth_env: TestClient):
    r = _login(auth_env, "analyst@example.com", "AnalystSecret1234!")
    assert r.status_code == 200
    tok = auth_env.cookies.get(SESSION_COOKIE_NAME)

    db = SessionLocal()
    try:
        sess = db.scalar(select(UserSession).where(UserSession.token_hash == hash_session_token(tok)))
        sess.expires_at = dt.datetime.now(dt.timezone.utc).replace(tzinfo=None) - dt.timedelta(minutes=5)
        db.commit()
    finally:
        db.close()

    assert auth_env.get("/api/auth/me").status_code == 401
    assert auth_env.get("/api/alerts").status_code == 401


def test_employee_rbac_isolation(auth_env: TestClient):
    assert _login(auth_env, "employee@example.com", "EmployeeSecret1234!").status_code == 200

    me = auth_env.get("/api/employee/me")
    assert me.status_code == 200
    body = me.json()
    assert body["account"]["email"] == "employee@example.com"
    assert body["subject"]["subject_key"] == "U100"
    assert [d["device_key"] for d in body["devices"]] == ["MAC-U100"]

    # Employee cannot access analyst or admin endpoints
    for path in ["/api/stats", "/api/alerts", "/api/user-days", "/api/audit", "/api/export/alerts", "/api/users", "/api/organization", "/api/devices", "/api/contact"]:
        assert auth_env.get(path).status_code == 403, f"employee should get 403 on {path}"

    assert auth_env.post("/api/users", json={
        "email": "new@example.com", "full_name": "New User", "password": "NewPassword1234!", "role": "employee"
    }).status_code == 403


def test_analyst_cannot_access_admin_but_can_review_with_derived_actor(auth_env: TestClient):
    # Admin ingests an insider event so an alert exists
    assert _login(auth_env, "admin@example.com", "AdminSecret1234!").status_code == 200
    now = dt.datetime(2026, 11, 1, 23, 30)
    events = [
        {"timestamp": now.isoformat(), "user_id": "U999", "department": "Sales", "role": "Rep",
         "event_type": "canary_hit", "device_id": "DEV-999", "resource": "CANARY", "sensitivity": "", "size_mb": 0, "file_ext": ""},
        {"timestamp": now.isoformat(), "user_id": "U999", "department": "Sales", "role": "Rep",
         "event_type": "download", "device_id": "DEV-999", "resource": "HR-DB", "sensitivity": "sensitive", "size_mb": 900, "file_ext": ""},
    ]
    assert auth_env.post("/api/events", json={"events": events}).status_code == 201

    # Switch to security_analyst
    assert _login(auth_env, "analyst@example.com", "AnalystSecret1234!").status_code == 200
    for admin_path in ["/api/users", "/api/organization", "/api/devices", "/api/contact"]:
        assert auth_env.get(admin_path).status_code == 403
    assert auth_env.post("/api/events", json={"events": events}).status_code == 403

    alerts = auth_env.get("/api/alerts").json()
    assert alerts
    aid = alerts[0]["id"]

    # Attempt to spoof analyst name in body; backend must record analyst@example.com
    rev = auth_env.post(f"/api/alerts/{aid}/review", json={
        "decision": "approved",
        "analyst": "admin@example.com",
        "notes": "Confirmed exfiltration",
    })
    assert rev.status_code == 200
    assert rev.json()["reviewed_by"] == "analyst@example.com"

    db = SessionLocal()
    try:
        entry = db.scalars(select(AuditLog).where(AuditLog.action == "alert_reviewed").order_by(AuditLog.id.desc())).first()
        assert entry is not None and entry.actor == "analyst@example.com"
    finally:
        db.close()


def test_admin_user_provisioning_and_role_management(auth_env: TestClient):
    assert _login(auth_env, "admin@example.com", "AdminSecret1234!").status_code == 200

    created = auth_env.post("/api/users", json={
        "email": "new.analyst@example.com",
        "full_name": "New Analyst",
        "password": "StrongPassword1234!",
        "role": "security_analyst",
    })
    assert created.status_code == 201
    uid = created.json()["id"]
    assert "password_hash" not in created.json()

    # Admin cannot self-deactivate
    users = auth_env.get("/api/users").json()
    admin_id = next(u["id"] for u in users if u["email"] == "admin@example.com")
    assert auth_env.patch(f"/api/users/{admin_id}", json={"is_active": False}).status_code == 400

    # Admin can deactivate another user and that user can no longer log in
    assert auth_env.patch(f"/api/users/{uid}", json={"is_active": False}).status_code == 200
    assert _login(auth_env, "new.analyst@example.com", "StrongPassword1234!").status_code == 401
