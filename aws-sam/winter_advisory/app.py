"""AWS SAM Lambda handler for ShaadiShield AI WinterAdvisoryFunction.

Evaluates winter weather conditions (temperature, precipitation, wind)
and returns structured guest safety recommendations.
Works 100% locally via `sam local invoke` or direct Python invocation
with zero AWS credentials or billable cloud calls.
"""

from __future__ import annotations

import json
from typing import Any, Dict, List


def evaluate_winter_advisory(payload: Dict[str, Any]) -> Dict[str, Any]:
    """Evaluate weather metrics and produce structured winter guest safety advisories."""
    condition = str(payload.get("condition", "Clear")).strip()
    temp_c_raw = payload.get("temperature_c")
    temp_c = float(temp_c_raw) if temp_c_raw is not None else None
    precip_mm = float(payload.get("precipitation_mm", 0.0) or 0.0)
    wind_kmh = float(payload.get("wind_kmh", 0.0) or 0.0)
    venue_name = str(payload.get("venue_name", "Wedding Venue")).strip()

    norm = condition.lower()
    uncomfortable_outdoor = False
    severity = "LOW"
    recommendations: List[str] = []

    if precip_mm >= 2.0 or "heavy rain" in norm:
        uncomfortable_outdoor = True
        severity = "HIGH"
        recommendations.extend([
            "Move outdoor seating and reception activities to sheltered indoor areas.",
            "Provide covered walkways and umbrellas at venue entrances.",
            "Notify guests in advance about wet-weather arrival routes.",
        ])
    elif precip_mm > 0.1 or "rain" in norm:
        uncomfortable_outdoor = True
        severity = "MODERATE"
        recommendations.extend([
            "Provide sheltered waiting areas near registration desks.",
            "Keep covered walkways ready for elderly guests and children.",
        ])

    if wind_kmh >= 30.0 or "strong wind" in norm or "wind" in norm:
        uncomfortable_outdoor = True
        if severity == "LOW":
            severity = "MODERATE"
        recommendations.append("Secure outdoor decor and avoid exposed lawn seating during gusts.")

    if (temp_c is not None and temp_c <= 14.0) or "cold" in norm or "winter" in norm or "chilly" in norm:
        uncomfortable_outdoor = True
        if severity == "LOW":
            severity = "MODERATE"
        recommendations.extend([
            "Keep warm clothing, shawls, and heaters available near outdoor seating.",
            "Plan outdoor photography during comfortable midday sunlight hours.",
            "Prioritize warm indoor waiting areas for elderly guests and children.",
        ])
    elif temp_c is not None and temp_c >= 35.0:
        uncomfortable_outdoor = True
        if severity == "LOW":
            severity = "MODERATE"
        recommendations.append("Provide shaded indoor seating and hydration stations.")

    if not uncomfortable_outdoor:
        recommendations.append(
            "Comfortable weather conditions. Outdoor welcome and photography can proceed as scheduled."
        )

    advisory_summary = (
        f"Winter Advisory for {venue_name}: {condition}"
        + (f" ({round(temp_c)}°C)" if temp_c is not None else "")
        + f" — Severity: {severity}. {recommendations[0]}"
    )

    return {
        "function": "WinterAdvisoryFunction",
        "venue_name": venue_name,
        "condition": condition,
        "temperature_c": temp_c,
        "precipitation_mm": precip_mm,
        "wind_kmh": wind_kmh,
        "uncomfortable_outdoor": uncomfortable_outdoor,
        "severity": severity,
        "recommendations": recommendations,
        "suggested_announcement": advisory_summary,
        "requires_organizer_approval": True,
    }


def lambda_handler(event: Dict[str, Any], _context: Any = None) -> Dict[str, Any]:
    """AWS Lambda entrypoint compatible with API Gateway and direct SAM invoke."""
    body = event.get("body", event)
    if isinstance(body, str):
        try:
            payload = json.loads(body)
        except json.JSONDecodeError:
            return {
                "statusCode": 400,
                "headers": {"Content-Type": "application/json"},
                "body": json.dumps({"error": "Invalid JSON payload"}),
            }
    elif isinstance(body, dict):
        payload = body
    else:
        payload = {}

    result = evaluate_winter_advisory(payload)
    return {
        "statusCode": 200,
        "headers": {"Content-Type": "application/json"},
        "body": json.dumps(result),
    }
