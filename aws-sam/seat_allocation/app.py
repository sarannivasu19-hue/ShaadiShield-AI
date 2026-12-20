"""AWS SAM Lambda handler for SeatAllocationFunction."""

from __future__ import annotations

import json
import logging
from typing import Any, Dict, List

logger = logging.getLogger("SeatAllocationFunction")
logger.setLevel(logging.INFO)


def allocate_consecutive_seats(payload: Dict[str, Any]) -> Dict[str, Any]:
    event_id = str(payload.get("event_id", "")).strip()
    guest_id = str(payload.get("guest_id", "")).strip()
    required = int(payload.get("attendee_count", 0) or 0)
    available_seats: List[Dict[str, Any]] = payload.get("available_seats", [])

    if not event_id or not guest_id or required < 1:
        raise ValueError("event_id, guest_id, and attendee_count >= 1 are required.")
    if len(available_seats) < required:
        raise ValueError("Insufficient available seats for this registration.")

    # Group by table_number to prefer consecutive seats at the same table
    by_table: Dict[int, List[Dict[str, Any]]] = {}
    for s in available_seats:
        if s.get("status", "AVAILABLE") == "AVAILABLE":
            t = int(s.get("table_number", 1))
            by_table.setdefault(t, []).append(s)

    chosen: List[Dict[str, Any]] = []
    for t_num in sorted(by_table.keys()):
        seats = sorted(by_table[t_num], key=lambda x: int(x.get("seat_number", 0)))
        if len(seats) >= required:
            chosen = seats[:required]
            break

    if not chosen:
        flat = [s for s in available_seats if s.get("status", "AVAILABLE") == "AVAILABLE"]
        if len(flat) < required:
            raise ValueError("Insufficient available seats.")
        chosen = flat[:required]

    logger.info(json.dumps({"event": "SEATS_ALLOCATED", "event_id": event_id, "guest_id": guest_id, "count": len(chosen)}))
    return {
        "function": "SeatAllocationFunction",
        "event_id": event_id,
        "guest_id": guest_id,
        "allocated_seat_ids": [s["id"] for s in chosen],
        "count": len(chosen),
    }


def lambda_handler(event: Dict[str, Any], _context: Any = None) -> Dict[str, Any]:
    body = event.get("body", event)
    try:
        payload = json.loads(body) if isinstance(body, str) else (body if isinstance(body, dict) else {})
        result = allocate_consecutive_seats(payload)
        return {"statusCode": 200, "headers": {"Content-Type": "application/json"}, "body": json.dumps(result)}
    except ValueError as exc:
        return {"statusCode": 400, "headers": {"Content-Type": "application/json"}, "body": json.dumps({"error": str(exc)})}
    except Exception as exc:
        logger.error(json.dumps({"event": "SEAT_ALLOCATION_ERROR", "error": str(exc)}))
        return {"statusCode": 500, "headers": {"Content-Type": "application/json"}, "body": json.dumps({"error": "Internal error"})}
