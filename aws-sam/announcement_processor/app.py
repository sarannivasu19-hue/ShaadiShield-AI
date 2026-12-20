"""AWS SAM Lambda handler for AnnouncementProcessorFunction (SQS / API)."""

from __future__ import annotations

import json
import logging
from typing import Any, Dict, List

logger = logging.getLogger("AnnouncementProcessorFunction")
logger.setLevel(logging.INFO)


def process_announcement_batch(payload: Dict[str, Any]) -> Dict[str, Any]:
    event_id = str(payload.get("event_id", "")).strip()
    announcement_id = str(payload.get("announcement_id", "")).strip()
    template = str(payload.get("message_template", "")).strip()
    recipients: List[Dict[str, Any]] = payload.get("recipients", [])

    if not event_id or not announcement_id or not template:
        raise ValueError("event_id, announcement_id, and message_template are required.")

    processed = []
    for r in recipients:
        rendered = (
            template.replace("{guest_name}", str(r.get("full_name", "Guest")))
            .replace("{table_number}", str(r.get("table_number", "Assigned Table")))
            .replace("{seat_numbers}", str(r.get("seat_numbers", "Assigned Seat")))
            .replace("{event_name}", str(payload.get("event_name", "Wedding Celebration")))
        )
        processed.append({"guest_id": r.get("guest_id"), "rendered_message": rendered, "status": "QUEUED"})

    logger.info(json.dumps({"event": "ANNOUNCEMENT_BATCH_PROCESSED", "event_id": event_id, "announcement_id": announcement_id, "count": len(processed)}))
    return {
        "function": "AnnouncementProcessorFunction",
        "event_id": event_id,
        "announcement_id": announcement_id,
        "processed_count": len(processed),
        "deliveries": processed,
    }


def lambda_handler(event: Dict[str, Any], _context: Any = None) -> Dict[str, Any]:
    body = event.get("body", event)
    try:
        payload = json.loads(body) if isinstance(body, str) else (body if isinstance(body, dict) else {})
        result = process_announcement_batch(payload)
        return {"statusCode": 200, "headers": {"Content-Type": "application/json"}, "body": json.dumps(result)}
    except ValueError as exc:
        return {"statusCode": 400, "headers": {"Content-Type": "application/json"}, "body": json.dumps({"error": str(exc)})}
    except Exception as exc:
        logger.error(json.dumps({"event": "ANNOUNCEMENT_PROCESSOR_ERROR", "error": str(exc)}))
        return {"statusCode": 500, "headers": {"Content-Type": "application/json"}, "body": json.dumps({"error": "Internal error"})}
