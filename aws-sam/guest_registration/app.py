"""AWS SAM Lambda handler for GuestRegistrationFunction."""

from __future__ import annotations

import json
import logging
import re
import uuid
from typing import Any, Dict

logger = logging.getLogger("GuestRegistrationFunction")
logger.setLevel(logging.INFO)


def process_guest_registration(payload: Dict[str, Any]) -> Dict[str, Any]:
    event_id = str(payload.get("event_id", "")).strip()
    full_name = str(payload.get("full_name", "")).strip()
    mobile = re.sub(r"\D", "", str(payload.get("mobile_number", "")))
    attendee_count = int(payload.get("attendee_count", 1) or 1)

    if not event_id or len(full_name) < 2 or len(mobile) < 7 or attendee_count < 1 or attendee_count > 20:
        raise ValueError("Invalid guest registration payload: event_id, full_name, mobile_number, and attendee_count (1-20) are required.")

    guest_id = f"GST{uuid.uuid4().hex[:8].upper()}"
    logger.info(json.dumps({"event": "GUEST_REGISTRATION_VALIDATED", "event_id": event_id, "guest_id": guest_id, "attendee_count": attendee_count}))
    return {
        "function": "GuestRegistrationFunction",
        "status": "VALIDATED",
        "guest_id": guest_id,
        "event_id": event_id,
        "attendee_count": attendee_count,
    }


def lambda_handler(event: Dict[str, Any], _context: Any = None) -> Dict[str, Any]:
    body = event.get("body", event)
    try:
        payload = json.loads(body) if isinstance(body, str) else (body if isinstance(body, dict) else {})
        result = process_guest_registration(payload)
        return {"statusCode": 201, "headers": {"Content-Type": "application/json"}, "body": json.dumps(result)}
    except ValueError as exc:
        logger.warning(json.dumps({"event": "GUEST_REGISTRATION_INVALID", "error": str(exc)}))
        return {"statusCode": 400, "headers": {"Content-Type": "application/json"}, "body": json.dumps({"error": str(exc)})}
    except Exception as exc:
        logger.error(json.dumps({"event": "GUEST_REGISTRATION_ERROR", "error": str(exc)}))
        return {"statusCode": 500, "headers": {"Content-Type": "application/json"}, "body": json.dumps({"error": "Internal error"})}
