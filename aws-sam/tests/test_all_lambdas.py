"""Unit tests for all 5 AWS SAM Lambda handlers and DynamoDB adapter."""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
BACKEND_DIR = ROOT / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.services.adapters import CloudWatchLogger, DynamoDBAdapter, S3StorageService  # noqa: E402


def _load_lambda(folder: str):
    path = ROOT / "aws-sam" / folder / "app.py"
    spec = importlib.util.spec_from_file_location(f"lambda_{folder}", path)
    mod = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(mod)
    return mod.lambda_handler


def test_guest_registration_lambda():
    handler = _load_lambda("guest_registration")
    ok = handler({"event_id": "EVT1001", "full_name": "Meera Iyer", "mobile_number": "9876543210", "attendee_count": 3}, None)
    assert ok["statusCode"] == 201
    assert json.loads(ok["body"])["status"] == "VALIDATED"

    bad = handler({"event_id": "", "full_name": "A"}, None)
    assert bad["statusCode"] == 400


def test_seat_allocation_lambda():
    handler = _load_lambda("seat_allocation")
    seats = [
        {"id": "S1", "table_number": 1, "seat_number": 1, "status": "AVAILABLE"},
        {"id": "S2", "table_number": 1, "seat_number": 2, "status": "AVAILABLE"},
        {"id": "S3", "table_number": 2, "seat_number": 1, "status": "AVAILABLE"},
    ]
    res = handler({"event_id": "EVT1001", "guest_id": "G1", "attendee_count": 2, "available_seats": seats}, None)
    assert res["statusCode"] == 200
    assert json.loads(res["body"])["allocated_seat_ids"] == ["S1", "S2"]


def test_announcement_processor_lambda():
    handler = _load_lambda("announcement_processor")
    res = handler(
        {
            "event_id": "EVT1001",
            "announcement_id": "ANN1",
            "event_name": "Royal Wedding",
            "message_template": "Welcome {guest_name} to {table_number}!",
            "recipients": [{"guest_id": "G1", "full_name": "Ravi", "table_number": "Table 1"}],
        },
        None,
    )
    assert res["statusCode"] == 200
    body = json.loads(res["body"])
    assert body["processed_count"] == 1
    assert body["deliveries"][0]["rendered_message"] == "Welcome Ravi to Table 1!"


def test_thank_you_processor_lambda():
    handler = _load_lambda("thank_you_processor")
    res = handler(
        {
            "event_id": "EVT1001",
            "thank_you_id": "TYM1",
            "bride_name": "Priya",
            "groom_name": "Arun",
            "message_text": "Thanks {guest_name} from {bride_name} & {groom_name}!",
            "recipients": [{"guest_id": "G1", "full_name": "Lakshmi"}],
        },
        None,
    )
    assert res["statusCode"] == 200
    body = json.loads(res["body"])
    assert body["deliveries"][0]["rendered_message"] == "Thanks Lakshmi from Priya & Arun!"


def test_dynamodb_s3_and_cloudwatch_adapters():
    ddb = DynamoDBAdapter("test_table")
    ddb.create_item("EVENT#EVT1", "GUEST#G1", {"name": "Sita"})
    assert ddb.get_item("EVENT#EVT1", "GUEST#G1")["name"] == "Sita"
    ddb.update_item("EVENT#EVT1", "GUEST#G1", {"status": "CHECKED_IN"})
    assert ddb.query_by_pk("EVENT#EVT1", "GUEST#")[0]["status"] == "CHECKED_IN"
    assert ddb.delete_item("EVENT#EVT1", "GUEST#G1") is True

    url = S3StorageService().get_presigned_url("sample.jpg")
    assert "sample.jpg" in url

    logged = CloudWatchLogger.log_event("TEST_EVENT", {"password": "secret", "event_id": "EVT1"})
    assert "password" not in logged
    assert logged["event_id"] == "EVT1"
