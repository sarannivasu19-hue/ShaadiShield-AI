"""Phase 2 end-to-end verification tests: security, DB persistence, guest CRUD, weather history, and voice files."""

from __future__ import annotations

import io
import os
import sys
import wave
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

from app.database.session import SessionLocal
from app.main import app
from app.middleware.security import _REVOKED_TOKENS, create_access_token
from app.models.entities import Event, Guest


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


def _make_wav() -> bytes:
    buf = io.BytesIO()
    with wave.open(buf, "w") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(16000)
        w.writeframes(b"\x00\x00" * 1600)
    return buf.getvalue()


def test_expired_and_persisted_revoked_tokens_and_role_separation(client: TestClient):
    # 1. Expired JWT must be rejected with 401
    expired = create_access_token({"sub": "ORG1001", "role": "ORGANIZER"}, expires_in=-10)
    r_exp = client.get("/api/auth/me", headers={"Authorization": f"Bearer {expired}"})
    assert r_exp.status_code == 401

    # 2. Login, logout, clear in-memory cache, and verify DB-persisted revocation still blocks token
    login = client.post("/api/auth/login", json={"email": "organizer@shaadishield.com", "password": "Demo@12345"})
    assert login.status_code == 200
    tok = login.json()["access_token"]
    lo = client.post("/api/auth/logout", headers={"Authorization": f"Bearer {tok}"})
    assert lo.status_code == 200
    _REVOKED_TOKENS.clear()
    r_rev = client.get("/api/auth/me", headers={"Authorization": f"Bearer {tok}"})
    assert r_rev.status_code == 401


def test_persistence_guest_crud_capacity_weather_history_and_voice(client: TestClient):
    login = client.post("/api/auth/login", json={"email": "organizer@shaadishield.com", "password": "Demo@12345"})
    assert login.status_code == 200
    hdr = {"Authorization": f"Bearer {login.json()['access_token']}"}

    # Create event with 4 seats total (2 tables x 2 seats)
    evt = client.post(
        "/api/events",
        headers=hdr,
        json={
            "name": "Phase2 Persistence Wedding",
            "bride_name": "Kavya",
            "groom_name": "Siddharth",
            "event_date": "2027-03-01",
            "event_time": "10:00 AM",
            "venue_name": "Winter Pavilion",
            "venue_address": "15 Valley Road",
            "num_tables": 2,
            "seats_per_table": 2,
        },
    ).json()
    eid, qrt = evt["id"], evt["qr_token"]

    # Register guest (2 seats)
    g_res = client.post(
        f"/api/public/events/{eid}/register?token={qrt}",
        json={
            "full_name": "Deepak Verma",
            "mobile_number": "9112233445",
            "attendee_count": 2,
            "preferred_language": "en",
            "confirm_attendance": True,
        },
    )
    assert g_res.status_code == 201
    gid = g_res.json()["guest"]["id"]
    gtok = g_res.json()["guest_access_token"]

    # Guest token cannot access organizer endpoints (role separation)
    assert client.get(f"/api/events/{eid}/guests", headers={"Authorization": f"Bearer {gtok}"}).status_code == 403

    # Verify DB persistence via a fresh SessionLocal (simulating restart)
    db2 = SessionLocal()
    try:
        assert db2.query(Event).filter(Event.id == eid).first() is not None
        assert db2.query(Guest).filter(Guest.id == gid).first() is not None
    finally:
        db2.close()

    # Over-capacity registration (3 seats when only 2 left) must be rejected
    over = client.post(
        f"/api/public/events/{eid}/register?token={qrt}",
        json={
            "full_name": "Overflow Group",
            "mobile_number": "9223344556",
            "attendee_count": 3,
            "preferred_language": "en",
            "confirm_attendance": True,
        },
    )
    assert over.status_code in (400, 409)

    # Edit guest
    upd = client.put(
        f"/api/events/{eid}/guests/{gid}",
        headers=hdr,
        json={"full_name": "Deepak K. Verma", "preferred_language": "hi"},
    )
    assert upd.status_code == 200
    assert upd.json()["full_name"] == "Deepak K. Verma"

    # Voice upload & playback
    v_res = client.post(
        f"/api/events/{eid}/voice-announcements",
        headers=hdr,
        data={"title": "Welcome Audio", "language": "en", "manual_transcript": "Welcome everyone!"},
        files={"audio": ("welcome.wav", _make_wav(), "audio/wav")},
    )
    assert v_res.status_code == 201
    audio_url = v_res.json()["audio_url"]
    play = client.get(f"{audio_url}?token={gtok}")
    assert play.status_code == 200 and len(play.content) > 100

    # Invalid file upload rejected
    bad_photo = client.post(
        f"/api/events/{eid}/thank-you-winter/upload-photo",
        headers=hdr,
        files={"file": ("malware.exe", b"MZ", "application/octet-stream")},
    )
    assert bad_photo.status_code == 400

    # Weather advisory saved to history & invalid city returns 400
    w_manual = client.post(
        f"/api/events/{eid}/weather",
        headers=hdr,
        json={"condition": "Cold Weather", "temperature_c": 9, "source": "manual_entry"},
    )
    assert w_manual.status_code == 200
    hist = client.get(f"/api/events/{eid}/weather/history", headers=hdr)
    assert hist.status_code == 200
    assert len(hist.json()["advisories"]) >= 1

    bad_city = client.post(
        f"/api/events/{eid}/weather/live",
        headers=hdr,
        json={"city": "XyzNonExistentCity99999"},
    )
    assert bad_city.status_code in (400, 503)

    # Delete guest releases all 2 seats
    del_g = client.delete(f"/api/events/{eid}/guests/{gid}", headers=hdr)
    assert del_g.status_code == 200
    assert del_g.json()["released_seats"] == 2

    # Clean up event
    assert client.delete(f"/api/events/{eid}", headers=hdr).status_code == 200
