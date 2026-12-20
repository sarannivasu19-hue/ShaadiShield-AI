"""Communication Center, Voice Announcements, Translation, and Weather Alerts."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.api.guests import _build_guest_seat_summary
from app.database.session import get_db
from app.middleware.security import decode_access_token, get_current_organizer, write_audit_log
from app.models.entities import (
    Announcement,
    Event,
    Guest,
    Notification,
    Organizer,
    Transcription,
    Translation,
    VoiceMessage,
    WeatherAdvisory,
)
from app.schemas import (
    AnnouncementCreateRequest,
    AnnouncementPreviewRequest,
    CommonWelcomeConfigRequest,
    TranscriptUpdateRequest,
    TranslationRequest,
    WeatherLiveFetchRequest,
    WeatherUpdateRequest,
)
from app.services.adapters import (
    LambdaAdvisoryService,
    NotificationService,
    QueueService,
    S3StorageService,
    TranscriptionService,
    TranslationService,
    WeatherService,
    render_personalized_message,
)
from app.websocket.manager import ws_manager

router = APIRouter(tags=["Communication, Voice & Weather"])


def _require_event(db: Session, event_id: str, org_id: str) -> Event:
    evt = db.query(Event).filter(Event.id == event_id).first()
    if not evt or evt.organizer_id != org_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")
    return evt


async def _dispatch_announcement(
    db: Session,
    evt: Event,
    ann: Announcement,
    voice_payload: Dict[str, Any] | None = None,
    selected_guest_ids: List[str] | None = None,
    scheduled_for: str | None = None,
) -> Dict[str, int]:
    """Create personalized Notifications for confirmed (or selected) guests and push via WebSocket."""
    q = db.query(Guest).filter(
        Guest.event_id == evt.id, Guest.status.in_(["CONFIRMED", "CHECKED_IN"])
    )
    if selected_guest_ids:
        q = q.filter(Guest.id.in_(selected_guest_ids))
    guests = q.all()
    queue_svc = QueueService()
    notif_svc = NotificationService()
    queue_svc.enqueue_broadcast(evt.id, ann.id)
    notif_svc.queue_external_if_enabled(evt.id, ann.message_template)

    delivered_ws = 0
    queued_offline = 0
    now = datetime.now(timezone.utc)

    for g in guests:
        seating = _build_guest_seat_summary(db, g.id)
        rendered = render_personalized_message(
            ann.message_template,
            guest_name=g.full_name,
            table_number=seating["primary_table"],
            seat_numbers=", ".join(seating["seat_labels"]) or "Pending",
            event_name=evt.name,
            event_date=evt.event_date,
            event_time=evt.event_time,
        )
        notif = Notification(
            id=f"NTF{uuid.uuid4().hex[:10].upper()}",
            event_id=evt.id,
            announcement_id=ann.id,
            guest_id=g.id,
            rendered_message=rendered,
            status="QUEUED",
        )
        db.add(notif)
        db.flush()

        ws_payload = {
            "type": "ANNOUNCEMENT",
            "notification_id": notif.id,
            "announcement_id": ann.id,
            "title": ann.title,
            "category": ann.category,
            "message": rendered,
            "is_personalized": ann.is_personalized,
            "created_at": ann.created_at.isoformat(),
            "voice": voice_payload,
        }
        if scheduled_for:
            sent = False
        else:
            sent = await ws_manager.send_to_guest(evt.id, g.id, ws_payload)
        if sent:
            notif.status = "DELIVERED"
            notif.delivered_at = now
            delivered_ws += 1
        else:
            queued_offline += 1

    ann.delivery_status = "DELIVERED" if (delivered_ws > 0 and queued_offline == 0) else "QUEUED"
    db.flush()
    return {
        "total_recipients": len(guests),
        "delivered_realtime": delivered_ws,
        "queued_offline": queued_offline,
    }


@router.put("/api/events/{event_id}/welcome-config")
def update_common_welcome_config(
    event_id: str,
    payload: CommonWelcomeConfigRequest,
    org: Organizer = Depends(get_current_organizer),
    db: Session = Depends(get_db),
):
    """Save the Organizer's automatic common welcome broadcast message & toggle."""
    evt = _require_event(db, event_id, org.id)
    evt.auto_welcome_enabled = payload.auto_welcome_enabled
    evt.common_welcome_message = payload.common_welcome_message.strip()
    write_audit_log(
        db,
        "ORGANIZER",
        org.id,
        "UPDATE_WELCOME_CONFIG",
        f"auto_welcome_enabled={evt.auto_welcome_enabled}",
        event_id=evt.id,
    )
    db.commit()
    return {
        "event_id": evt.id,
        "auto_welcome_enabled": evt.auto_welcome_enabled,
        "common_welcome_message": evt.common_welcome_message,
    }


@router.post("/api/events/{event_id}/announcements/preview")
def preview_personalized_announcement(
    event_id: str,
    payload: AnnouncementPreviewRequest,
    org: Organizer = Depends(get_current_organizer),
    db: Session = Depends(get_db),
):
    evt = _require_event(db, event_id, org.id)
    sample_guests = (
        db.query(Guest)
        .filter(Guest.event_id == evt.id, Guest.status.in_(["CONFIRMED", "CHECKED_IN"]))
        .limit(4)
        .all()
    )
    previews = []
    for g in sample_guests:
        seating = _build_guest_seat_summary(db, g.id)
        previews.append({
            "guest_name": g.full_name,
            "table_number": seating["primary_table"],
            "rendered_message": render_personalized_message(
                payload.message_template,
                guest_name=g.full_name,
                table_number=seating["primary_table"],
                seat_numbers=", ".join(seating["seat_labels"]) or "Pending",
                event_name=evt.name,
                event_date=evt.event_date,
                event_time=evt.event_time,
            ),
        })
    return {"previews": previews}


@router.get("/api/events/{event_id}/announcements")
def list_event_announcements(
    event_id: str,
    org: Organizer = Depends(get_current_organizer),
    db: Session = Depends(get_db),
):
    evt = _require_event(db, event_id, org.id)
    anns = (
        db.query(Announcement)
        .filter(Announcement.event_id == evt.id)
        .order_by(Announcement.created_at.desc())
        .all()
    )
    results = []
    for a in anns:
        notifs = db.query(Notification).filter(Notification.announcement_id == a.id).all()
        stats = {
            "total": len(notifs),
            "delivered": sum(1 for n in notifs if n.status in ("DELIVERED", "READ")),
            "read": sum(1 for n in notifs if n.status == "READ"),
            "queued": sum(1 for n in notifs if n.status == "QUEUED"),
            "failed": sum(1 for n in notifs if n.status == "FAILED"),
        }
        voice_data = None
        if a.voice_message_id:
            vm = db.query(VoiceMessage).filter(VoiceMessage.id == a.voice_message_id).first()
            trn = db.query(Transcription).filter(Transcription.voice_message_id == a.voice_message_id).first()
            if vm:
                voice_data = {
                    "id": vm.id,
                    "audio_url": f"/api/media/voice/{vm.file_path}",
                    "original_filename": vm.original_filename,
                    "duration_seconds": vm.duration_seconds,
                    "original_language": vm.original_language,
                    "transcription_status": vm.transcription_status,
                    "organizer_name": org.full_name,
                    "transcript": trn.text if trn else "",
                    "is_demo_transcript": trn.is_demo_transcript if trn else True,
                    "provider": trn.provider if trn else "demo_manual",
                }
        translations = db.query(Translation).filter(Translation.announcement_id == a.id).all()
        results.append({
            "id": a.id,
            "title": a.title,
            "message_template": a.message_template,
            "category": a.category,
            "is_personalized": a.is_personalized,
            "delivery_status": a.delivery_status,
            "is_demo": a.is_demo,
            "created_at": a.created_at.isoformat(),
            "stats": stats,
            "voice": voice_data,
            "translations": [
                {
                    "id": t.id,
                    "target_language": t.target_language,
                    "translated_text": t.translated_text,
                    "provider": t.provider,
                    "is_demo_translation": t.is_demo_translation,
                }
                for t in translations
            ],
        })
    return {"announcements": results}


@router.post("/api/events/{event_id}/announcements", status_code=status.HTTP_201_CREATED)
async def create_and_broadcast_announcement(
    event_id: str,
    payload: AnnouncementCreateRequest,
    org: Organizer = Depends(get_current_organizer),
    db: Session = Depends(get_db),
):
    evt = _require_event(db, event_id, org.id)
    if payload.category == "WEATHER" and not payload.weather_approved:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Weather announcements must be explicitly approved by the Organizer.",
        )

    if payload.target_mode == "SELECTED" and not payload.selected_guest_ids:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Please select at least one guest when targeting selected guests.",
        )

    is_pers = payload.is_personalized or any(
        token in payload.message_template
        for token in ("{guest_name}", "{table_number}", "{seat_numbers}")
    )
    ann = Announcement(
        id=f"ANN{uuid.uuid4().hex[:8].upper()}",
        event_id=evt.id,
        organizer_id=org.id,
        title=payload.title.strip(),
        message_template=payload.message_template.strip(),
        category=payload.category,
        is_personalized=is_pers,
        delivery_status="QUEUED" if payload.scheduled_for else "CREATED",
        weather_approved=payload.weather_approved,
    )
    db.add(ann)
    db.flush()

    stats = await _dispatch_announcement(
        db,
        evt,
        ann,
        selected_guest_ids=payload.selected_guest_ids if payload.target_mode == "SELECTED" else None,
        scheduled_for=payload.scheduled_for,
    )
    write_audit_log(
        db, "ORGANIZER", org.id, "BROADCAST_ANNOUNCEMENT",
        f"Broadcast {ann.id} ({ann.category}) to {stats['total_recipients']} guest(s)",
        event_id=evt.id,
    )
    db.commit()
    return {"id": ann.id, "title": ann.title, "category": ann.category, "stats": stats}


ALLOWED_AUDIO_EXTENSIONS = {".webm", ".ogg", ".opus", ".mp4", ".m4a", ".wav", ".mp3", ".aac"}


@router.post("/api/events/{event_id}/voice-announcements", status_code=status.HTTP_201_CREATED)
async def upload_voice_announcement(
    event_id: str,
    audio: UploadFile = File(...),
    title: str = Form("Voice Announcement"),
    language: str = Form("en"),
    duration_seconds: int = Form(0),
    transcript: str = Form(""),
    org: Organizer = Depends(get_current_organizer),
    db: Session = Depends(get_db),
):
    evt = _require_event(db, event_id, org.id)
    raw_bytes = await audio.read()
    if not raw_bytes:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Audio file is empty")

    orig_name = Path(audio.filename or "recording.webm").name
    ext = Path(orig_name).suffix.lower() or ".webm"
    if ext not in ALLOWED_AUDIO_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported audio format '{ext}'. Allowed: {', '.join(sorted(ALLOWED_AUDIO_EXTENSIONS))}",
        )

    storage = S3StorageService()
    saved = storage.save_audio(raw_bytes, ext)

    has_manual_transcript = bool(transcript and transcript.strip())
    trn_status = "MANUAL_DEMO" if has_manual_transcript else "NONE"

    vm = VoiceMessage(
        id=f"VM{uuid.uuid4().hex[:8].upper()}",
        event_id=evt.id,
        organizer_id=org.id,
        file_path=saved["file_path"],
        original_filename=orig_name,
        content_type=(audio.content_type or "audio/webm").split(";")[0].strip(),
        duration_seconds=max(0, int(duration_seconds)),
        original_language=language,
        transcription_status=trn_status,
        storage_provider=saved["provider"],
    )
    db.add(vm)
    db.flush()

    trn_svc = TranscriptionService()
    trn_result = trn_svc.transcribe(saved["file_path"], language=language, manual_transcript=transcript)
    trn = Transcription(
        id=f"TRN{uuid.uuid4().hex[:8].upper()}",
        voice_message_id=vm.id,
        text=trn_result["text"],
        language=trn_result["language"],
        provider=trn_result["provider"],
        is_demo_transcript=trn_result["is_demo_transcript"],
    )
    db.add(trn)
    db.flush()

    ann = Announcement(
        id=f"ANN{uuid.uuid4().hex[:8].upper()}",
        event_id=evt.id,
        organizer_id=org.id,
        title=title.strip() or "Voice Announcement",
        message_template=trn.text,
        category="VOICE",
        is_personalized=False,
        delivery_status="CREATED",
        voice_message_id=vm.id,
    )
    db.add(ann)
    db.flush()

    voice_payload = {
        "id": vm.id,
        "audio_url": f"/api/media/voice/{vm.file_path}",
        "original_filename": vm.original_filename,
        "duration_seconds": vm.duration_seconds,
        "original_language": vm.original_language,
        "transcription_status": vm.transcription_status,
        "organizer_name": org.full_name,
        "transcript": trn.text,
        "is_demo_transcript": trn.is_demo_transcript,
    }
    stats = await _dispatch_announcement(db, evt, ann, voice_payload=voice_payload)
    write_audit_log(
        db, "ORGANIZER", org.id, "VOICE_BROADCAST",
        f"Uploaded voice {vm.id} and broadcast {ann.id}", event_id=evt.id,
    )
    db.commit()
    return {
        "announcement_id": ann.id,
        "voice_message_id": vm.id,
        "audio_url": voice_payload["audio_url"],
        "transcript": trn.text,
        "is_demo_transcript": trn.is_demo_transcript,
        "stats": stats,
    }


@router.put("/api/events/{event_id}/voice/{voice_id}/transcript")
def update_voice_transcript(
    event_id: str,
    voice_id: str,
    payload: TranscriptUpdateRequest,
    org: Organizer = Depends(get_current_organizer),
    db: Session = Depends(get_db),
):
    _require_event(db, event_id, org.id)
    trn = db.query(Transcription).filter(Transcription.voice_message_id == voice_id).first()
    if not trn:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Transcription not found")
    trn.text = payload.text.strip()
    ann = db.query(Announcement).filter(Announcement.voice_message_id == voice_id).first()
    if ann:
        ann.message_template = trn.text
        for notif in db.query(Notification).filter(Notification.announcement_id == ann.id).all():
            notif.rendered_message = trn.text
    db.commit()
    return {"voice_message_id": voice_id, "text": trn.text}


@router.post("/api/events/{event_id}/announcements/{announcement_id}/translate")
def translate_announcement(
    event_id: str,
    announcement_id: str,
    payload: TranslationRequest,
    org: Organizer = Depends(get_current_organizer),
    db: Session = Depends(get_db),
):
    _require_event(db, event_id, org.id)
    ann = (
        db.query(Announcement)
        .filter(Announcement.id == announcement_id, Announcement.event_id == event_id)
        .first()
    )
    if not ann:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Announcement not found")

    svc = TranslationService()
    res = svc.translate(
        ann.message_template,
        target_language=payload.target_language,
        source_language="en",
        manual_translation=payload.manual_translation,
    )

    existing = (
        db.query(Translation)
        .filter(
            Translation.announcement_id == ann.id,
            Translation.target_language == payload.target_language,
        )
        .first()
    )
    if existing:
        existing.translated_text = res["translated_text"]
        existing.provider = res["provider"]
        existing.is_demo_translation = res["is_demo_translation"]
    else:
        existing = Translation(
            id=f"TRL{uuid.uuid4().hex[:8].upper()}",
            announcement_id=ann.id,
            source_language="en",
            target_language=payload.target_language,
            translated_text=res["translated_text"],
            provider=res["provider"],
            is_demo_translation=res["is_demo_translation"],
        )
        db.add(existing)
    db.commit()
    return {
        "announcement_id": ann.id,
        "target_language": existing.target_language,
        "translated_text": existing.translated_text,
        "provider": existing.provider,
        "is_demo_translation": existing.is_demo_translation,
    }


@router.get("/api/media/voice/{filename}")
def serve_voice_audio(
    filename: str,
    token: str = Query(..., min_length=10),
    db: Session = Depends(get_db),
):
    """Serve voice audio only to authenticated Organizers or Guests of the owning event."""
    claims = decode_access_token(token)
    safe_name = Path(filename).name
    vm = db.query(VoiceMessage).filter(VoiceMessage.file_path == safe_name).first()
    if not vm:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Voice recording not found")

    role = claims.get("role")
    sub = claims.get("sub")
    if role == "ORGANIZER":
        if vm.organizer_id != sub:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")
    elif role == "GUEST":
        if claims.get("event_id") != vm.event_id:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied for this event's audio")
        guest_exists = db.query(Guest.id).filter(Guest.id == sub, Guest.event_id == vm.event_id).first()
        if not guest_exists:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")
    else:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")

    storage = S3StorageService()
    path = storage.get_local_path(safe_name)
    if not path.exists():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Audio file not found")
    return FileResponse(path, media_type=vm.content_type or "audio/webm")


# ---------------------------------------------------------------------------
# Weather Intelligence Endpoints
# ---------------------------------------------------------------------------
@router.get("/api/events/{event_id}/weather/history")
def get_weather_advisory_history(
    event_id: str,
    org: Organizer = Depends(get_current_organizer),
    db: Session = Depends(get_db),
):
    import json

    _require_event(db, event_id, org.id)
    rows = (
        db.query(WeatherAdvisory)
        .filter(WeatherAdvisory.event_id == event_id)
        .order_by(WeatherAdvisory.created_at.desc())
        .limit(25)
        .all()
    )
    return {
        "advisories": [
            {
                "id": r.id,
                "condition": r.condition,
                "temperature_c": r.temperature_c,
                "source": r.source,
                "resolved_location": r.resolved_location,
                "severity": r.severity,
                "uncomfortable_outdoor": bool(r.uncomfortable_outdoor),
                "suggested_announcement": r.suggested_announcement,
                "recommendations": json.loads(r.recommendations_json or "[]"),
                "organizer_approved": bool(r.organizer_approved),
                "created_at": r.created_at.isoformat(),
            }
            for r in rows
        ]
    }


@router.post("/api/events/{event_id}/weather")
def update_event_weather(
    event_id: str,
    payload: WeatherUpdateRequest,
    org: Organizer = Depends(get_current_organizer),
    db: Session = Depends(get_db),
):
    import json

    evt = _require_event(db, event_id, org.id)
    evt.weather_status = payload.condition.strip()
    evt.weather_temp_c = payload.temperature_c
    evt.weather_source = payload.source
    evt.weather_updated_at = datetime.now(timezone.utc)

    svc = WeatherService()
    suggestion = svc.suggest_announcement(evt.weather_status, evt.weather_temp_c)
    advisory = LambdaAdvisoryService().evaluate_winter_weather(
        {
            "venue_name": evt.venue_name,
            "condition": evt.weather_status,
            "temperature_c": evt.weather_temp_c,
        }
    )
    db.add(
        WeatherAdvisory(
            id=f"WAD{uuid.uuid4().hex[:8].upper()}",
            event_id=evt.id,
            condition=evt.weather_status,
            temperature_c=evt.weather_temp_c,
            source=evt.weather_source,
            severity=advisory.get("severity", "LOW"),
            uncomfortable_outdoor=bool(advisory.get("uncomfortable_outdoor", False)),
            suggested_announcement=suggestion,
            recommendations_json=json.dumps(advisory.get("recommendations", [])),
            organizer_approved=False,
        )
    )
    db.commit()

    return {
        "condition": evt.weather_status,
        "temperature_c": evt.weather_temp_c,
        "source": evt.weather_source,
        "updated_at": evt.weather_updated_at.isoformat(),
        "suggested_announcement": suggestion,
        "winter_advisory": advisory,
    }


@router.post("/api/events/{event_id}/weather/live")
async def fetch_live_event_weather(
    event_id: str,
    payload: WeatherLiveFetchRequest,
    org: Organizer = Depends(get_current_organizer),
    db: Session = Depends(get_db),
):
    import json

    evt = _require_event(db, event_id, org.id)
    svc = WeatherService()
    resolved_location = None
    try:
        lat = payload.latitude
        lon = payload.longitude
        if payload.city and payload.city.strip():
            geo = await svc.geocode_city(payload.city.strip())
            lat = geo["latitude"]
            lon = geo["longitude"]
            resolved_location = geo["resolved_name"]
        if lat is None or lon is None:
            raise ValueError("Provide either a city name or latitude/longitude coordinates.")
        live = await svc.fetch_live_weather(lat, lon)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Unable to fetch live weather: {exc}",
        ) from exc

    evt.weather_status = live["condition"]
    evt.weather_temp_c = live["temperature_c"]
    evt.weather_source = live["source"]
    evt.weather_updated_at = datetime.now(timezone.utc)

    suggestion = svc.suggest_announcement(evt.weather_status, evt.weather_temp_c)
    advisory = LambdaAdvisoryService().evaluate_winter_weather(
        {
            "venue_name": evt.venue_name,
            "condition": evt.weather_status,
            "temperature_c": evt.weather_temp_c,
            "precipitation_mm": live.get("precipitation_mm", 0.0),
            "wind_kmh": live.get("wind_kmh", 0.0),
        }
    )
    db.add(
        WeatherAdvisory(
            id=f"WAD{uuid.uuid4().hex[:8].upper()}",
            event_id=evt.id,
            condition=evt.weather_status,
            temperature_c=evt.weather_temp_c,
            source=evt.weather_source,
            resolved_location=resolved_location,
            severity=advisory.get("severity", "LOW"),
            uncomfortable_outdoor=bool(advisory.get("uncomfortable_outdoor", False)),
            suggested_announcement=suggestion,
            recommendations_json=json.dumps(advisory.get("recommendations", [])),
            organizer_approved=False,
        )
    )
    db.commit()

    return {
        **live,
        "resolved_location": resolved_location,
        "updated_at": evt.weather_updated_at.isoformat(),
        "suggested_announcement": suggestion,
        "winter_advisory": advisory,
    }
