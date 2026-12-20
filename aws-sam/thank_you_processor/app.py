"""AWS SAM Lambda handler for ThankYouMessageProcessorFunction."""

from __future__ import annotations

import json
import logging
from typing import Any, Dict, List

logger = logging.getLogger("ThankYouMessageProcessorFunction")
logger.setLevel(logging.INFO)


def process_thank_you_batch(payload: Dict[str, Any]) -> Dict[str, Any]:
    event_id = str(payload.get("event_id", "")).strip()
    thank_you_id = str(payload.get("thank_you_id", "")).strip()
    template = str(payload.get("message_text", "")).strip()
    bride = str(payload.get("bride_name", "Bride")).strip()
    groom = str(payload.get("groom_name", "Groom")).strip()
    recipients: List[Dict[str, Any]] = payload.get("recipients", [])

    if not event_id or not thank_you_id or not template:
        raise ValueError("event_id, thank_you_id, and message_text are required.")

    deliveries = []
    for r in recipients:
        rendered = (
            template.replace("{guest_name}", str(r.get("full_name", "Guest")))
            .replace("{bride_name}", bride)
            .replace("{groom_name}", groom)
            .replace("{event_name}", str(payload.get("event_name", "Wedding Celebration")))
        )
        deliveries.append({"guest_id": r.get("guest_id"), "rendered_message": rendered, "status": "QUEUED"})

    logger.info(json.dumps({"event": "THANK_YOU_BATCH_PROCESSED", "event_id": event_id, "thank_you_id": thank_you_id, "count": len(deliveries)}))
    return {
        "function": "ThankYouMessageProcessorFunction",
        "event_id": event_id,
        "thank_you_id": thank_you_id,
        "processed_count": len(deliveries),
        "deliveries": deliveries,
    }


def lambda_handler(event: Dict[str, Any], _context: Any = None) -> Dict[str, Any]:
    body = event.get("body", event)
    try:
        payload = json.loads(body) if isinstance(body, str) else (body if isinstance(body, dict) else {})
        result = process_thank_you_batch(payload)
        return {"statusCode": 200, "headers": {"Content-Type": "application/json"}, "body": json.dumps(result)}
    except ValueError as exc:
        return {"statusCode": 400, "headers": {"Content-Type": "application/json"}, "body": json.dumps({"error": str(exc)})}
    except Exception as exc:
        logger.error(json.dumps({"event": "THANK_YOU_PROCESSOR_ERROR", "error": str(exc)}))
        return {"statusCode": 500, "headers": {"Content-Type": "application/json"}, "body": json.dumps({"error": "Internal error"})}
