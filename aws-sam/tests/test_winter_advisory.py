"""Automated unit tests for WinterAdvisoryFunction (AWS SAM Lambda)."""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path

LAMBDA_APP = Path(__file__).resolve().parent.parent / "winter_advisory" / "app.py"
_spec = importlib.util.spec_from_file_location("winter_advisory_app", LAMBDA_APP)
_mod = importlib.util.module_from_spec(_spec)
assert _spec and _spec.loader
_spec.loader.exec_module(_mod)
lambda_handler = _mod.lambda_handler


def test_winter_advisory_cold_weather():
    event = {
        "body": json.dumps(
            {
                "venue_name": "Heritage Courtyard",
                "condition": "Cold Weather",
                "temperature_c": 10,
                "precipitation_mm": 0.0,
                "wind_kmh": 12.0,
            }
        )
    }
    resp = lambda_handler(event, None)
    assert resp["statusCode"] == 200
    body = json.loads(resp["body"])
    assert body["function"] == "WinterAdvisoryFunction"
    assert body["uncomfortable_outdoor"] is True
    assert body["severity"] == "MODERATE"
    assert body["requires_organizer_approval"] is True
    assert any("warm clothing" in r.lower() for r in body["recommendations"])


def test_winter_advisory_heavy_rain():
    resp = lambda_handler(
        {
            "venue_name": "Garden Lawn",
            "condition": "Heavy Rain",
            "temperature_c": 16,
            "precipitation_mm": 5.4,
            "wind_kmh": 25.0,
        },
        None,
    )
    assert resp["statusCode"] == 200
    body = json.loads(resp["body"])
    assert body["uncomfortable_outdoor"] is True
    assert body["severity"] == "HIGH"


def test_winter_advisory_clear_weather():
    resp = lambda_handler(
        {
            "venue_name": "Main Hall",
            "condition": "Clear",
            "temperature_c": 22,
            "precipitation_mm": 0.0,
            "wind_kmh": 6.0,
        },
        None,
    )
    assert resp["statusCode"] == 200
    body = json.loads(resp["body"])
    assert body["uncomfortable_outdoor"] is False
    assert body["severity"] == "LOW"
