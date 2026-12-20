"""Tests for full Authentication flows and Platform Administrator RBAC."""

from __future__ import annotations

import os
import sys
import uuid
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

BACKEND_DIR = Path(__file__).resolve().parent.parent
TEST_DB = BACKEND_DIR / "test_shaadishield.db"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))
if str(BACKEND_DIR.parent) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR.parent))

os.environ.setdefault("DATABASE_URL", f"sqlite:///{TEST_DB.as_posix()}")
os.environ.setdefault("APP_MODE", "local_demo")

from app.main import app


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


def test_organizer_register_verify_refresh_reset_and_logout(client: TestClient):
    email = f"org_{uuid.uuid4().hex[:8]}@example.com"
    reg = client.post(
        "/api/auth/register",
        json={
            "full_name": "Rohan Mehta",
            "email": email,
            "password": "Password123!",
            "organization_name": "Mehta Weddings",
        },
    )
    assert reg.status_code == 201
    data = reg.json()
    assert data["role"] == "ORGANIZER"
    access_token = data["access_token"]
    refresh_token = data["refresh_token"]
    ver_token = data["verification_token"]

    # Verify email
    v_res = client.post("/api/auth/verify-email", json={"token": ver_token})
    assert v_res.status_code == 200
    assert v_res.json()["verified"] is True

    # Refresh token
    ref_res = client.post("/api/auth/refresh", json={"refresh_token": refresh_token})
    assert ref_res.status_code == 200
    assert ref_res.json()["access_token"]

    # Forgot & reset password
    fg = client.post("/api/auth/forgot-password", json={"email": email})
    assert fg.status_code == 200
    reset_tok = fg.json()["reset_token"]
    rs = client.post("/api/auth/reset-password", json={"token": reset_tok, "new_password": "NewPassword123!"})
    assert rs.status_code == 200

    # Login with new password
    login = client.post("/api/auth/login", json={"email": email, "password": "NewPassword123!"})
    assert login.status_code == 200

    # Logout revokes current token
    lo = client.post("/api/auth/logout", headers={"Authorization": f"Bearer {access_token}"})
    assert lo.status_code == 200
    me_after = client.get("/api/auth/me", headers={"Authorization": f"Bearer {access_token}"})
    assert me_after.status_code == 401


def test_admin_rbac_and_account_management(client: TestClient):
    from app.api.auth import ensure_default_admin
    from app.database.session import SessionLocal
    from app.models.entities import Organizer

    os.environ["DEFAULT_ADMIN_USERNAME"] = "Admin"
    os.environ["DEFAULT_ADMIN_PASSWORD"] = "1906"

    db = SessionLocal()
    try:
        ensure_default_admin(db)
        # Duplicate initialization must not create a second Admin or overwrite password
        ensure_default_admin(db)
        admins = db.query(Organizer).filter(Organizer.username == "Admin").all()
        assert len(admins) == 1
        assert admins[0].password_hash.startswith("pbkdf2_sha256$")
        assert "1906" not in admins[0].password_hash
    finally:
        db.close()

    # Normal organizer cannot access admin overview
    org_login = client.post("/api/auth/login", json={"email": "organizer@shaadishield.com", "password": "Demo@12345"})
    assert org_login.status_code == 200
    org_token = org_login.json()["access_token"]
    denied = client.get("/api/admin/overview", headers={"Authorization": f"Bearer {org_token}"})
    assert denied.status_code == 403

    # Incorrect admin password rejected
    bad_adm = client.post("/api/auth/login", json={"email": "Admin", "password": "wrong"})
    assert bad_adm.status_code == 401

    # Admin login with initial credentials succeeds & requires password change on first login
    adm_login = client.post("/api/auth/login", json={"email": "Admin", "password": "1906"})
    assert adm_login.status_code == 200
    assert adm_login.json()["role"] == "ADMIN"
    assert adm_login.json()["must_change_password"] is True
    first_tok = adm_login.json()["access_token"]

    # Blocked from /api/admin/overview until initial password is changed
    blocked = client.get("/api/admin/overview", headers={"Authorization": f"Bearer {first_tok}"})
    assert blocked.status_code == 403

    # Weak password rejected
    weak = client.post(
        "/api/auth/change-password",
        headers={"Authorization": f"Bearer {first_tok}"},
        json={"current_password": "1906", "new_password": "weak"},
    )
    assert weak.status_code in (400, 422)

    # Strong password accepted; old token invalidated; new token works
    chg = client.post(
        "/api/auth/change-password",
        headers={"Authorization": f"Bearer {first_tok}"},
        json={"current_password": "1906", "new_password": "StrongAdmin#2026"},
    )
    assert chg.status_code == 200
    assert chg.json()["must_change_password"] is False
    new_tok = chg.json()["access_token"]

    # Old token is now invalid
    assert client.get("/api/admin/overview", headers={"Authorization": f"Bearer {first_tok}"}).status_code == 401

    # New token accesses admin overview
    ov = client.get("/api/admin/overview", headers={"Authorization": f"Bearer {new_tok}"})
    assert ov.status_code == 200
    body = ov.json()
    assert body["stats"]["total_events"] >= 1
    assert "aws_status" in body
