"""Phase 3 tests: AWS adapter connection checks, real WebSocket delivery, and security controls."""

from __future__ import annotations

import os
import sys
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

from app.config import Settings
from app.main import app
from app.services.adapters import (
    CloudWatchLogger,
    CognitoAuthAdapter,
    DynamoDBAdapter,
    NotificationService,
    QueueService,
    S3StorageService,
)


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


def test_aws_adapters_report_unconnected_without_credentials(client: TestClient):
    for status_obj in (
        CognitoAuthAdapter().check_connection(),
        DynamoDBAdapter().check_connection(),
        S3StorageService().check_connection(),
        QueueService().check_connection(),
        NotificationService().check_connection(),
        CloudWatchLogger.check_connection(),
    ):
        assert status_obj["connected"] is False
        assert "reason" in status_obj

    adm = client.post("/api/auth/login", json={"email": "Admin", "password": "StrongAdmin#2026"})
    assert adm.status_code == 200
    ov = client.get("/api/admin/overview", headers={"Authorization": f"Bearer {adm.json()['access_token']}"})
    assert ov.status_code == 200
    aws_status = ov.json()["aws_status"]
    for key in ("cognito", "dynamodb", "s3_storage", "lambda_winter_advisory", "sqs_queue", "sns_notifications", "cloudwatch"):
        assert aws_status[key]["connected"] is False


def test_realtime_websocket_announcement_delivery(client: TestClient):
    login = client.post("/api/auth/login", json={"email": "organizer@shaadishield.com", "password": "Demo@12345"})
    assert login.status_code == 200
    hdr = {"Authorization": f"Bearer {login.json()['access_token']}"}

    evt = client.post(
        "/api/events",
        headers=hdr,
        json={
            "name": "WebSocket Live Wedding",
            "bride_name": "Neha",
            "groom_name": "Rohan",
            "event_date": "2027-04-01",
            "event_time": "11:00 AM",
            "venue_name": "Crystal Hall",
            "venue_address": "10 Lake Rd",
            "num_tables": 2,
            "seats_per_table": 4,
        },
    ).json()
    eid, qrt = evt["id"], evt["qr_token"]

    g = client.post(
        f"/api/public/events/{eid}/register?token={qrt}",
        json={
            "full_name": "WS Listener",
            "mobile_number": "9334455667",
            "attendee_count": 1,
            "preferred_language": "en",
            "confirm_attendance": True,
        },
    ).json()
    gtok = g["guest_access_token"]

    with client.websocket_connect(f"/ws/events/{eid}?token={gtok}") as ws:
        conn_msg = ws.receive_json()
        assert conn_msg["type"] == "CONNECTED"

        b_res = client.post(
            f"/api/events/{eid}/announcements",
            headers=hdr,
            json={
                "title": "Live WS Test",
                "message_template": "Hello {guest_name}, welcome to {table_number}!",
                "category": "GENERAL",
                "target_mode": "ALL",
            },
        )
        assert b_res.status_code == 201
        assert b_res.json()["stats"]["delivered_realtime"] == 1

        pushed = ws.receive_json()
        assert pushed["type"] == "ANNOUNCEMENT"
        assert "WS Listener" in pushed["message"]

    assert client.delete(f"/api/events/{eid}", headers=hdr).status_code == 200


def test_production_secret_validation():
    prev_mode = os.environ.get("APP_MODE")
    prev_sec = os.environ.get("APP_SECRET_KEY")
    try:
        os.environ["APP_MODE"] = "production"
        os.environ["APP_SECRET_KEY"] = "dev-only-shaadishield-secret-change-in-production"
        with pytest.raises(RuntimeError):
            Settings()
    finally:
        if prev_mode is None:
            os.environ.pop("APP_MODE", None)
        else:
            os.environ["APP_MODE"] = prev_mode
        if prev_sec is None:
            os.environ.pop("APP_SECRET_KEY", None)
        else:
            os.environ["APP_SECRET_KEY"] = prev_sec
