"""Comprehensive automated tests for ShaadiShield AI (Tests 1-16)."""

from __future__ import annotations

import concurrent.futures
import io
import os
import sys
import wave
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

# Point tests to an isolated temporary SQLite DB
BACKEND_DIR = Path(__file__).resolve().parent.parent
TEST_DB = BACKEND_DIR / "test_shaadishield.db"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))
if str(BACKEND_DIR.parent) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR.parent))

os.environ["DATABASE_URL"] = f"sqlite:///{TEST_DB.as_posix()}"
os.environ["APP_MODE"] = "local_demo"

from app.database.session import Base, SessionLocal, engine
from app.main import app
from scripts.seed_demo import seed_database


@pytest.fixture(autouse=True, scope="module")
def setup_test_db():
    engine.dispose()
    if TEST_DB.exists():
        TEST_DB.unlink()
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    seed_database(db)
    db.close()
    yield
    engine.dispose()
    if TEST_DB.exists():
        TEST_DB.unlink()


client = TestClient(app)


def _login_organizer() -> str:
    resp = client.post(
        "/api/auth/login",
        json={"email": "organizer@shaadishield.com", "password": "Demo@12345"},
    )
    assert resp.status_code == 200, resp.text
    return resp.json()["access_token"]


def _auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def _make_wav_bytes() -> bytes:
    buf = io.BytesIO()
    with wave.open(buf, "w") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(16000)
        w.writeframes(b"\x00\x00" * 1600)
    return buf.getvalue()


def test_01_organizer_login_and_dashboard():
    token = _login_organizer()
    me = client.get("/api/auth/me", headers=_auth(token))
    assert me.status_code == 200
    assert me.json()["email"] == "organizer@shaadishield.com"

    summary = client.get("/api/events/EVT1001/summary", headers=_auth(token))
    assert summary.status_code == 200
    metrics = summary.json()["metrics"]
    assert metrics["total_capacity"] == 100
    assert metrics["confirmed_registrations"] == 15
    assert metrics["available_seats"] + metrics["allocated_seats"] == 100


def test_02_03_create_event_and_qr_generation():
    token = _login_organizer()
    create = client.post(
        "/api/events",
        headers=_auth(token),
        json={
            "name": "Vikram & Anjali Reception",
            "bride_name": "Anjali Rao",
            "groom_name": "Vikram Iyer",
            "event_date": "2027-01-15",
            "event_time": "06:30 PM",
            "venue_name": "Emerald Grand Hall",
            "venue_address": "MG Road, Bengaluru",
            "num_tables": 2,
            "seats_per_table": 4,
            "description": "Test reception event",
        },
    )
    assert create.status_code == 201, create.text
    evt = create.json()
    assert evt["total_capacity"] == 8
    assert evt["qr_token"]

    qr_resp = client.get(f"/api/events/{evt['id']}/qr", headers=_auth(token))
    assert qr_resp.status_code == 200
    assert qr_resp.headers["content-type"] == "image/png"
    assert len(qr_resp.content) > 200


def test_04_05_06_guest_registration_seats_and_duplicate_prevention():
    token = _login_organizer()
    evt = client.get("/api/events/EVT1001", headers=_auth(token)).json()
    qr_token = evt["qr_token"]

    # Register 4 attendees
    reg = client.post(
        f"/api/public/events/EVT1001/register?token={qr_token}",
        json={
            "full_name": "Senthil Kumar",
            "mobile_number": "9998887771",
            "attendee_count": 4,
            "preferred_language": "ta",
            "confirm_attendance": True,
        },
    )
    assert reg.status_code == 201, reg.text
    data = reg.json()
    assert len(data["seating"]["assignments"]) == 4
    seat_labels = data["seating"]["seat_labels"]
    assert len(set(seat_labels)) == 4  # 4 unique individual seats

    # Duplicate prevention
    dup = client.post(
        f"/api/public/events/EVT1001/register?token={qr_token}",
        json={
            "full_name": "Senthil Kumar Duplicate",
            "mobile_number": "9998887771",
            "attendee_count": 2,
            "confirm_attendance": True,
        },
    )
    assert dup.status_code == 409


def test_07_08_15_broadcast_personalized_and_offline_retrieval():
    token = _login_organizer()
    evt = client.get("/api/events/EVT1001", headers=_auth(token)).json()
    qr_token = evt["qr_token"]

    # Register a new guest (offline)
    reg = client.post(
        f"/api/public/events/EVT1001/register?token={qr_token}",
        json={
            "full_name": "Lavanya Devi",
            "mobile_number": "9998887772",
            "attendee_count": 2,
            "preferred_language": "en",
            "confirm_attendance": True,
        },
    )
    assert reg.status_code == 201
    guest_jwt = reg.json()["guest_access_token"]
    table_label = reg.json()["seating"]["primary_table"]

    # Send personalized welcome broadcast while guest is offline
    bc = client.post(
        "/api/events/EVT1001/announcements",
        headers=_auth(token),
        json={
            "title": "Personal Welcome",
            "message_template": "Welcome, {guest_name}! Please proceed to {table_number}.",
            "category": "WELCOME",
            "is_personalized": True,
        },
    )
    assert bc.status_code == 201
    assert bc.json()["stats"]["total_recipients"] >= 16

    # Guest retrieves missed announcement when returning
    anns = client.get("/api/guest/announcements", headers=_auth(guest_jwt))
    assert anns.status_code == 200
    items = anns.json()["announcements"]
    assert any(
        f"Welcome, Lavanya Devi! Please proceed to {table_label}." in a["message"]
        for a in items
    )


def test_09_10_11_voice_transcript_and_translation():
    token = _login_organizer()
    wav_bytes = _make_wav_bytes()

    resp = client.post(
        "/api/events/EVT1001/voice-announcements",
        headers=_auth(token),
        data={
            "title": "Dinner Voice Note",
            "language": "en",
            "duration_seconds": "2",
            "transcript": "Dinner is served in the main banquet hall.",
        },
        files={"audio": ("dinner.wav", wav_bytes, "audio/wav")},
    )
    assert resp.status_code == 201, resp.text
    ann_id = resp.json()["announcement_id"]
    audio_url = resp.json()["audio_url"]

    # Verify audio playback endpoint requires valid event token & serves bytes
    unauth = client.get(audio_url)
    assert unauth.status_code == 422  # missing token

    audio_resp = client.get(f"{audio_url}?token={token}")
    assert audio_resp.status_code == 200
    assert len(audio_resp.content) > 100

    # Verify Guest from EVT1001 can play it & see metadata, while Guest from another event is denied (403)
    evt1_info = client.get("/api/events/EVT1001", headers=_auth(token)).json()
    g1 = client.post(
        f"/api/public/events/EVT1001/register?token={evt1_info['qr_token']}",
        json={"full_name": "Voice Listener", "mobile_number": "9998887779", "attendee_count": 1, "confirm_attendance": True},
    ).json()
    g1_audio = client.get(f"{audio_url}?token={g1['guest_access_token']}")
    assert g1_audio.status_code == 200

    g1_anns = client.get("/api/guest/announcements", headers=_auth(g1["guest_access_token"])).json()["announcements"]
    voice_ann = next(a for a in g1_anns if a["announcement_id"] == ann_id)
    assert voice_ann["voice"]["organizer_name"]
    assert voice_ann["voice"]["original_filename"] == "dinner.wav"
    assert voice_ann["voice"]["transcription_status"] == "MANUAL_DEMO"

    other_evt = client.post(
        "/api/events",
        headers=_auth(token),
        json={
            "name": "Other Wedding",
            "bride_name": "Xi",
            "groom_name": "Yu",
            "event_date": "2027-04-01",
            "event_time": "10:00 AM",
            "venue_name": "Hall 2",
            "venue_address": "Address 2",
            "num_tables": 1,
            "seats_per_table": 4,
        },
    ).json()
    other_guest = client.post(
        f"/api/public/events/{other_evt['id']}/register?token={other_evt['qr_token']}",
        json={"full_name": "Other Guest", "mobile_number": "9998887788", "attendee_count": 1, "confirm_attendance": True},
    ).json()
    denied_audio = client.get(f"{audio_url}?token={other_guest['guest_access_token']}")
    assert denied_audio.status_code == 403

    # Unsupported audio file type rejected
    bad_ext = client.post(
        "/api/events/EVT1001/voice-announcements",
        headers=_auth(token),
        data={"title": "Bad File"},
        files={"audio": ("malware.exe", b"MZ", "application/octet-stream")},
    )
    assert bad_ext.status_code == 400

    # Translate to Tamil (clearly labelled demo translation)
    tr = client.post(
        f"/api/events/EVT1001/announcements/{ann_id}/translate",
        headers=_auth(token),
        json={"target_language": "ta"},
    )
    assert tr.status_code == 200
    assert tr.json()["is_demo_translation"] is True
    assert "DEMO TA" in tr.json()["translated_text"]


def test_12_weather_alert_approval():
    token = _login_organizer()
    w = client.post(
        "/api/events/EVT1001/weather",
        headers=_auth(token),
        json={"condition": "Heavy Rain", "temperature_c": 24, "source": "manual_entry"},
    )
    assert w.status_code == 200
    suggestion = w.json()["suggested_announcement"]
    assert "indoor" in suggestion.lower()

    # Unapproved weather broadcast is rejected
    blocked = client.post(
        "/api/events/EVT1001/announcements",
        headers=_auth(token),
        json={
            "title": "Rain Alert",
            "message_template": suggestion,
            "category": "WEATHER",
            "weather_approved": False,
        },
    )
    assert blocked.status_code == 400

    # Approved weather broadcast succeeds
    approved = client.post(
        "/api/events/EVT1001/announcements",
        headers=_auth(token),
        json={
            "title": "Rain Alert",
            "message_template": suggestion,
            "category": "WEATHER",
            "weather_approved": True,
        },
    )
    assert approved.status_code == 201


def test_13_14_attendance_and_authorization():
    token = _login_organizer()
    evt = client.get("/api/events/EVT1001", headers=_auth(token)).json()
    qr_token = evt["qr_token"]

    reg = client.post(
        f"/api/public/events/EVT1001/register?token={qr_token}",
        json={
            "full_name": "Harish Shankar",
            "mobile_number": "9998887773",
            "attendee_count": 2,
            "confirm_attendance": True,
        },
    )
    assert reg.status_code == 201
    guest_id = reg.json()["guest"]["id"]
    guest_jwt = reg.json()["guest_access_token"]

    # Check in succeeds once, prevents duplicate check-in
    ci1 = client.post(f"/api/events/EVT1001/attendance/{guest_id}/checkin", headers=_auth(token))
    assert ci1.status_code == 200
    ci2 = client.post(f"/api/events/EVT1001/attendance/{guest_id}/checkin", headers=_auth(token))
    assert ci2.status_code == 409

    # Guest cannot access Organizer endpoints
    denied = client.get("/api/events/EVT1001/guests", headers=_auth(guest_jwt))
    assert denied.status_code == 403


def test_16_seat_allocation_concurrency():
    token = _login_organizer()
    resp = client.post(
        "/api/events",
        headers=_auth(token),
        json={
            "name": "Concurrency Test Event",
            "bride_name": "Anu",
            "groom_name": "Bala",
            "event_date": "2027-02-01",
            "event_time": "10:00 AM",
            "venue_name": "Mini Hall",
            "venue_address": "Test Address",
            "num_tables": 1,
            "seats_per_table": 4,
        },
    )
    assert resp.status_code == 201, resp.text
    evt = resp.json()

    def attempt(idx: int):
        return client.post(
            f"/api/public/events/{evt['id']}/register?token={evt['qr_token']}",
            json={
                "full_name": f"Racer {idx}",
                "mobile_number": f"888000000{idx}",
                "attendee_count": 2,
                "confirm_attendance": True,
            },
        )

    with concurrent.futures.ThreadPoolExecutor(max_workers=5) as ex:
        results = list(ex.map(attempt, range(5)))

    succeeded = [r for r in results if r.status_code == 201]
    assert len(succeeded) == 2  # Only 2 groups of 2 fit in 4 seats!

    allocated_seats = []
    for r in succeeded:
        allocated_seats.extend(r.json()["seating"]["seat_labels"])
    assert len(allocated_seats) == 4
    assert len(set(allocated_seats)) == 4  # Zero double allocation!


def test_17_wedding_info_auto_welcome_and_private_chat():
    token = _login_organizer()

    # TEST 1: Organizer creates an event with Bride/Groom & optional parent details + primary selection
    evt_resp = client.post(
        "/api/events",
        headers=_auth(token),
        json={
            "name": "Saran & Priya Wedding",
            "bride_name": "Priya",
            "groom_name": "Saran",
            "bride_father_name": "Rajan",
            "groom_mother_name": "Lakshmi",
            "primary_wedding_person": "GROOM",
            "event_date": "2027-03-10",
            "event_time": "09:00 AM",
            "venue_name": "Grand Heritage Hall",
            "venue_address": "Chennai",
            "num_tables": 3,
            "seats_per_table": 6,
        },
    )
    assert evt_resp.status_code == 201, evt_resp.text
    evt = evt_resp.json()
    assert evt["primary_wedding_person"] == "GROOM"
    assert evt["bride_father_name"] == "Rajan"
    assert evt["bride_mother_name"] is None

    # TEST 2: Organizer saves common welcome message
    wc_resp = client.put(
        f"/api/events/{evt['id']}/welcome-config",
        headers=_auth(token),
        json={
            "auto_welcome_enabled": True,
            "common_welcome_message": "Welcome to our wedding celebration! Please enjoy the feast.",
        },
    )
    assert wc_resp.status_code == 200
    assert wc_resp.json()["auto_welcome_enabled"] is True

    # Register Guest 1 and Guest 2
    g1 = client.post(
        f"/api/public/events/{evt['id']}/register?token={evt['qr_token']}",
        json={
            "full_name": "Arun Kumar",
            "mobile_number": "9876500001",
            "attendee_count": 4,
            "confirm_attendance": True,
        },
    ).json()
    g2 = client.post(
        f"/api/public/events/{evt['id']}/register?token={evt['qr_token']}",
        json={
            "full_name": "Meera Nair",
            "mobile_number": "9876500002",
            "attendee_count": 2,
            "confirm_attendance": True,
        },
    ).json()

    # TEST 3: Guest 1 logs into dashboard for the first time -> receives BOTH welcomes automatically
    dash1 = client.get("/api/guest/dashboard", headers=_auth(g1["guest_access_token"]))
    assert dash1.status_code == 200
    welcomes1 = dash1.json()["welcome_messages"]
    assert len(welcomes1) == 2
    types1 = {w["welcome_type"]: w["message_text"] for w in welcomes1}
    assert "Arun Kumar" in types1["PERSONALIZED"]
    assert "Saran & Priya" in types1["PERSONALIZED"]
    assert "Table 01" in types1["PERSONALIZED"]
    assert types1["COMMON"] == "Welcome to our wedding celebration! Please enjoy the feast."

    # TEST 4: Subsequent login does NOT duplicate welcome messages
    dash1_again = client.get("/api/guest/dashboard", headers=_auth(g1["guest_access_token"]))
    assert dash1_again.status_code == 200
    assert len(dash1_again.json()["welcome_messages"]) == 2

    # TEST 5: Guest 1 sends a private text message to Organizer
    chat_send = client.post(
        "/api/guest/chat",
        headers=_auth(g1["guest_access_token"]),
        json={"message_text": "Could you please help me find my table?"},
    )
    assert chat_send.status_code == 201
    conv_id = chat_send.json()["conversation_id"]

    # TEST 6: Organizer sees Guest name, mobile, table number, and unread count in Inbox
    inbox = client.get(f"/api/events/{evt['id']}/messages", headers=_auth(token))
    assert inbox.status_code == 200
    assert inbox.json()["total_unread"] == 1
    conv_summary = inbox.json()["conversations"][0]
    assert conv_summary["guest_name"] == "Arun Kumar"
    assert conv_summary["mobile_number"] == "9876500001"
    assert conv_summary["table_number"] == "Table 01"

    # TEST 7: Organizer opens conversation and replies -> Guest receives reply
    reply = client.post(
        f"/api/events/{evt['id']}/messages/{conv_id}/reply",
        headers=_auth(token),
        json={"message_text": "Your table is Table 01. Our staff will assist you."},
    )
    assert reply.status_code == 201

    guest_chat = client.get("/api/guest/chat", headers=_auth(g1["guest_access_token"]))
    assert guest_chat.status_code == 200
    msgs = guest_chat.json()["messages"]
    assert len(msgs) == 2
    assert msgs[1]["sender_role"] == "ORGANIZER"
    assert "Table 01" in msgs[1]["message_text"]

    # TEST 8: Guest 2 cannot access Guest 1's conversation
    forbidden = client.get(f"/api/guest/chat/{conv_id}", headers=_auth(g2["guest_access_token"]))
    assert forbidden.status_code == 403
