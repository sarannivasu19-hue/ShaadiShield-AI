"""Tests for Thank You & Winter Experience Recommendations feature."""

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


def _login_demo_organizer(client: TestClient) -> dict:
    res = client.post(
        "/api/auth/login",
        json={"email": "organizer@shaadishield.com", "password": "Demo@12345"},
    )
    assert res.status_code == 200, res.text
    return {"Authorization": f"Bearer {res.json()['access_token']}"}


def test_thank_you_and_winter_recommendations_end_to_end(client: TestClient):
    org_headers = _login_demo_organizer(client)

    # Create a fresh wedding event so tests are isolated from demo data
    evt_res = client.post(
        "/api/events",
        headers=org_headers,
        json={
            "name": "Karthik & Divya Winter Wedding",
            "bride_name": "Divya",
            "groom_name": "Karthik",
            "event_date": "2027-01-15",
            "event_time": "10:00 AM",
            "venue_name": "Emerald Lawn",
            "venue_address": "100 Hill Road, Ooty",
            "num_tables": 4,
            "seats_per_table": 6,
            "description": "Winter celebration",
        },
    )
    assert evt_res.status_code == 201
    evt = evt_res.json()
    evt_id = evt["id"]
    qr_token = evt["qr_token"]

    # Register two guests
    g1_res = client.post(
        f"/api/public/events/{evt_id}/register?token={qr_token}",
        json={
            "full_name": "Ananya Rao",
            "mobile_number": "9988776655",
            "attendee_count": 2,
            "family_details": "Family",
            "preferred_language": "en",
            "confirm_attendance": True,
        },
    )
    assert g1_res.status_code == 201
    g1_token = g1_res.json()["guest_access_token"]
    g1_id = g1_res.json()["guest"]["id"]

    g2_res = client.post(
        f"/api/public/events/{evt_id}/register?token={qr_token}",
        json={
            "full_name": "Vikram Nair",
            "mobile_number": "9988776644",
            "attendee_count": 1,
            "family_details": "Friend",
            "preferred_language": "en",
            "confirm_attendance": True,
        },
    )
    assert g2_res.status_code == 201
    g2_token = g2_res.json()["guest_access_token"]

    # 1. Organizer creates a Thank-You message
    ty_create = client.post(
        f"/api/events/{evt_id}/thank-you",
        headers=org_headers,
        json={
            "title": "Warmest Thanks",
            "message_text": "Dear {guest_name}, thank you for celebrating with {bride_name} & {groom_name}!",
            "bride_name": "Divya",
            "groom_name": "Karthik",
            "photo_url": "/api/thank-you-winter/photos/sample.jpg",
            "target_mode": "SELECTED",
            "selected_guest_ids": [g1_id],
            "organizer_approved": True,
        },
    )
    assert ty_create.status_code == 201
    ty_id = ty_create.json()["id"]

    # 2. Organizer edits the Thank-You message
    ty_edit = client.put(
        f"/api/events/{evt_id}/thank-you/{ty_id}",
        headers=org_headers,
        json={
            "title": "Updated Warmest Thanks",
            "message_text": "Dear {guest_name}, we loved having you at {event_name}! Love, {bride_name} & {groom_name}.",
        },
    )
    assert ty_edit.status_code == 200
    assert ty_edit.json()["title"] == "Updated Warmest Thanks"

    # 3. Organizer sends the Thank-You message to selected guest (g1)
    ty_send = client.post(
        f"/api/events/{evt_id}/thank-you/{ty_id}/send",
        headers=org_headers,
        json={"send_now": True},
    )
    assert ty_send.status_code == 200
    assert ty_send.json()["status"] == "SENT"
    assert ty_send.json()["delivery_stats"]["total"] == 1

    # 4. Guest 1 sees personalized thank-you message; Guest 2 (not selected) does not
    g1_ty = client.get(
        "/api/guest/thank-you-winter",
        headers={"Authorization": f"Bearer {g1_token}"},
    )
    assert g1_ty.status_code == 200
    msgs = g1_ty.json()["thank_you_messages"]
    assert len(msgs) == 1
    assert "Ananya Rao" in msgs[0]["message"]
    assert "Divya & Karthik" in msgs[0]["message"]
    delivery_id = msgs[0]["delivery_id"]

    # Mark as read
    read_res = client.post(
        f"/api/guest/thank-you/{delivery_id}/read",
        headers={"Authorization": f"Bearer {g1_token}"},
    )
    assert read_res.status_code == 200
    assert read_res.json()["status"] == "READ"

    g2_ty = client.get(
        "/api/guest/thank-you-winter",
        headers={"Authorization": f"Bearer {g2_token}"},
    )
    assert g2_ty.status_code == 200
    assert len(g2_ty.json()["thank_you_messages"]) == 0

    # 5. Organizer adds and edits a Winter Place Recommendation
    rec_create = client.post(
        f"/api/events/{evt_id}/winter-recommendations",
        headers=org_headers,
        json={
            "place_name": "Pine Ridge Viewpoint (Demo)",
            "category": "Scenic viewpoints",
            "winter_experience_tag": "Sunset photography",
            "description": "Calm winter sunset spot.",
            "full_address": "12 Ridge Rd, Ooty",
            "google_maps_url": "https://maps.google.com/?q=11.41,76.69",
            "distance_from_venue": "3.5 km",
            "estimated_travel_time": "10 mins",
            "suggested_visiting_time": "5:00 PM – 6:15 PM",
            "opening_hours": "Unverified (Demo)",
            "transport_info": "Local cabs available at gate",
            "organizer_notes": "Bring a jacket",
            "organizer_approved": True,
        },
    )
    assert rec_create.status_code == 201
    rec_id = rec_create.json()["id"]

    rec_edit = client.put(
        f"/api/events/{evt_id}/winter-recommendations/{rec_id}",
        headers=org_headers,
        json={"distance_from_venue": "3.8 km"},
    )
    assert rec_edit.status_code == 200
    assert rec_edit.json()["distance_from_venue"] == "3.8 km"

    # 6. Guest sees the approved recommendation with map link for THIS wedding only
    g1_after = client.get(
        "/api/guest/thank-you-winter",
        headers={"Authorization": f"Bearer {g1_token}"},
    )
    assert g1_after.status_code == 200
    recs = g1_after.json()["recommendations"]
    assert len(recs) == 1
    assert recs[0]["place_name"] == "Pine Ridge Viewpoint (Demo)"
    assert recs[0]["google_maps_url"] == "https://maps.google.com/?q=11.41,76.69"
    assert recs[0]["event_id"] == evt_id

    # 7. Organizer deletes the recommendation
    del_res = client.delete(
        f"/api/events/{evt_id}/winter-recommendations/{rec_id}",
        headers=org_headers,
    )
    assert del_res.status_code == 200
    assert del_res.json()["deleted"] is True

    # 8. Weather advisory invokes AWS SAM WinterAdvisoryFunction
    w_res = client.post(
        f"/api/events/{evt_id}/weather",
        headers=org_headers,
        json={"condition": "Cold Weather", "temperature_c": 10, "source": "manual_entry"},
    )
    assert w_res.status_code == 200
    adv = w_res.json()["winter_advisory"]
    assert adv["function"] == "WinterAdvisoryFunction"
    assert adv["uncomfortable_outdoor"] is True
    assert adv["requires_organizer_approval"] is True

    # 9. Selected-guest announcement targeting
    ann_sel = client.post(
        f"/api/events/{evt_id}/announcements",
        headers=org_headers,
        json={
            "title": "VIP Update",
            "message_template": "Hi {guest_name}, please meet at {table_number}.",
            "category": "GENERAL",
            "target_mode": "SELECTED",
            "selected_guest_ids": [g1_id],
        },
    )
    assert ann_sel.status_code == 201
    assert ann_sel.json()["stats"]["total_recipients"] == 1

    # 10. Organizer deletes the test event
    del_evt = client.delete(f"/api/events/{evt_id}", headers=org_headers)
    assert del_evt.status_code == 200
    assert del_evt.json()["deleted"] is True
