"""Public QR registration, atomic seat allocation, Organizer guest management, and Guest Portal."""

from __future__ import annotations

import json
import secrets
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Literal, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.algorithms.seat_allocator import (
    InsufficientSeatsError,
    _ALLOCATION_LOCK,
    allocate_seats_for_guest,
    release_seats_for_guest,
)
from app.database.session import get_db
from app.middleware.security import (
    create_access_token,
    get_current_guest,
    get_current_organizer,
    hash_guest_token,
    rate_limit_dep,
    write_audit_log,
)
from app.models.entities import (
    Announcement,
    Event,
    Guest,
    GuestMember,
    GuestWelcomeDelivery,
    Invitation,
    Notification,
    Organizer,
    Seat,
    SeatAssignment,
    SeatingTable,
    Transcription,
    Translation,
    VoiceMessage,
)
from app.schemas import GuestRegisterRequest

router = APIRouter(tags=["Guests & Registration"])


def _build_guest_seat_summary(db: Session, guest_id: str) -> Dict[str, Any]:
    assignments = (
        db.query(SeatAssignment)
        .filter(SeatAssignment.guest_id == guest_id, SeatAssignment.is_active.is_(True))
        .all()
    )
    details: List[Dict[str, Any]] = []
    table_labels = set()
    seat_labels = []
    for asn in assignments:
        member = db.query(GuestMember).filter(GuestMember.id == asn.guest_member_id).first()
        table = db.query(SeatingTable).filter(SeatingTable.id == asn.table_id).first()
        seat = db.query(Seat).filter(Seat.id == asn.seat_id).first()
        if table and seat:
            table_labels.add(table.table_label)
            seat_labels.append(seat.seat_label)
            details.append({
                "assignment_id": asn.id,
                "member_id": asn.guest_member_id,
                "member_name": member.member_name if member else "Attendee",
                "table_id": table.id,
                "table_number": table.table_number,
                "table_label": table.table_label,
                "seat_id": seat.id,
                "seat_number": seat.seat_number,
                "seat_label": seat.seat_label,
                "seat_status": seat.status,
                "assigned_by": asn.assigned_by,
            })
    details.sort(key=lambda x: (x["table_number"], x["seat_number"]))
    return {
        "tables": sorted(table_labels),
        "primary_table": sorted(table_labels)[0] if table_labels else "Unassigned",
        "seat_labels": sorted(seat_labels),
        "assignments": details,
    }


@router.get("/api/public/events/{event_id}")
def get_public_event_info(
    event_id: str,
    token: str = Query(..., min_length=4),
    db: Session = Depends(get_db),
):
    """Return non-sensitive event info for the QR registration page."""
    evt = db.query(Event).filter(Event.id == event_id).first()
    if not evt or not secrets.compare_digest(evt.qr_token, token):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Invalid or expired Event QR registration link.",
        )
    available = db.query(Seat).filter(Seat.event_id == evt.id, Seat.status == "AVAILABLE").count()
    try:
        schedule = json.loads(evt.schedule_json or "[]")
    except json.JSONDecodeError:
        schedule = []
    return {
        "id": evt.id,
        "name": evt.name,
        "bride_name": evt.bride_name,
        "groom_name": evt.groom_name,
        "event_date": evt.event_date,
        "event_time": evt.event_time,
        "venue_name": evt.venue_name,
        "venue_address": evt.venue_address,
        "description": evt.description,
        "total_capacity": evt.total_capacity,
        "available_seats": available,
        "schedule": schedule,
        "is_demo": evt.is_demo,
    }


@router.post(
    "/api/public/events/{event_id}/register",
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(rate_limit_dep(20, 60))],
)
def register_guest_via_qr(
    event_id: str,
    payload: GuestRegisterRequest,
    token: str = Query(..., min_length=4),
    db: Session = Depends(get_db),
):
    """Register a Guest via the single Event QR code and atomically allocate individual seats."""
    evt = db.query(Event).filter(Event.id == event_id).first()
    if not evt or not secrets.compare_digest(evt.qr_token, token):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Invalid Event QR token. Cannot register for this event.",
        )
    if not payload.confirm_attendance:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Please confirm attendance before submitting registration.",
        )

    clean_phone = "".join(ch for ch in payload.mobile_number if ch.isdigit())
    if len(clean_phone) < 7:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Please enter a valid mobile number.",
        )

    existing = (
        db.query(Guest)
        .filter(Guest.event_id == evt.id, Guest.mobile_number == clean_phone)
        .first()
    )
    if existing and existing.status != "CANCELLED":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A registration with this mobile number already exists for this event.",
        )

    raw_guest_token = secrets.token_urlsafe(32)
    guest_id = f"GST{uuid.uuid4().hex[:8].upper()}"

    try:
        with _ALLOCATION_LOCK:
            guest = Guest(
                id=guest_id,
                event_id=evt.id,
                full_name=payload.full_name.strip(),
                mobile_number=clean_phone,
                attendee_count=payload.attendee_count,
                family_details=payload.family_details.strip(),
                preferred_language=payload.preferred_language,
                requires_accommodation=payload.requires_accommodation,
                requires_transport=payload.requires_transport,
                children_count=payload.children_count,
                attending_days_json=json.dumps(payload.attending_days or [1]),
                status="CONFIRMED",
                access_token_hash=hash_guest_token(raw_guest_token),
                is_demo=False,
            )
            db.add(guest)
            db.flush()

            # Build individual attendee records
            supplied = [n.strip() for n in (payload.member_names or []) if n.strip()]
            members: list[GuestMember] = []
            first_name = guest.full_name.split()[0]
            for idx in range(payload.attendee_count):
                if idx == 0:
                    m_name = guest.full_name
                elif idx < len(supplied):
                    m_name = supplied[idx]
                else:
                    m_name = f"{first_name} Family Member {idx}"
                mem = GuestMember(
                    id=f"{guest_id}-M{idx+1}",
                    guest_id=guest_id,
                    event_id=evt.id,
                    member_name=m_name,
                    is_primary=(idx == 0),
                )
                db.add(mem)
                members.append(mem)
            db.flush()

            allocate_seats_for_guest(db, evt.id, guest, members, "AUTO_ALGORITHM")

            # Update matching invitation status if found
            inv = (
                db.query(Invitation)
                .filter(Invitation.event_id == evt.id, Invitation.mobile_number == clean_phone)
                .first()
            )
            if inv:
                inv.status = "CONFIRMED"

            write_audit_log(
                db, "GUEST", guest.id, "QR_REGISTER",
                f"{guest.full_name} registered {guest.attendee_count} attendee(s)",
                event_id=evt.id,
            )
            db.commit()
    except InsufficientSeatsError as exc:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    except Exception:
        db.rollback()
        raise

    seat_summary = _build_guest_seat_summary(db, guest.id)
    access_jwt = create_access_token({"sub": guest.id, "role": "GUEST", "event_id": evt.id})

    return {
        "guest_access_token": access_jwt,
        "guest": {
            "id": guest.id,
            "event_id": guest.event_id,
            "full_name": guest.full_name,
            "mobile_number": guest.mobile_number,
            "attendee_count": guest.attendee_count,
            "preferred_language": guest.preferred_language,
            "status": guest.status,
        },
        "seating": seat_summary,
        "event": {
            "id": evt.id,
            "name": evt.name,
            "event_date": evt.event_date,
            "event_time": evt.event_time,
            "venue_name": evt.venue_name,
        },
    }


@router.get("/api/events/{event_id}/guests")
def list_event_guests(
    event_id: str,
    search: str = Query(default=""),
    org: Organizer = Depends(get_current_organizer),
    db: Session = Depends(get_db),
):
    evt = db.query(Event).filter(Event.id == event_id).first()
    if not evt or evt.organizer_id != org.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")

    q = db.query(Guest).filter(Guest.event_id == evt.id)
    if search.strip():
        term = f"%{search.strip()}%"
        q = q.filter((Guest.full_name.ilike(term)) | (Guest.mobile_number.ilike(term)))

    guests = q.order_by(Guest.registered_at.desc()).all()
    out = []
    for g in guests:
        seating = _build_guest_seat_summary(db, g.id)
        out.append({
            "id": g.id,
            "event_id": g.event_id,
            "full_name": g.full_name,
            "mobile_number": g.mobile_number,
            "attendee_count": g.attendee_count,
            "family_details": g.family_details,
            "preferred_language": g.preferred_language,
            "status": g.status,
            "is_demo": g.is_demo,
            "registered_at": g.registered_at.isoformat(),
            "seating": seating,
        })
    return {"guests": out, "total": len(out)}


@router.post("/api/events/{event_id}/guests/{guest_id}/cancel")
def cancel_guest_registration(
    event_id: str,
    guest_id: str,
    org: Organizer = Depends(get_current_organizer),
    db: Session = Depends(get_db),
):
    evt = db.query(Event).filter(Event.id == event_id).first()
    if not evt or evt.organizer_id != org.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")
    guest = db.query(Guest).filter(Guest.id == guest_id, Guest.event_id == event_id).first()
    if not guest:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Guest not found")

    released = release_seats_for_guest(db, event_id, guest_id)
    guest.status = "CANCELLED"
    write_audit_log(
        db, "ORGANIZER", org.id, "CANCEL_GUEST",
        f"Cancelled {guest.full_name}; released {released} seat(s)", event_id=event_id,
    )
    db.commit()
    return {"cancelled": True, "released_seats": released}


class GuestUpdateRequest(BaseModel):
    full_name: Optional[str] = Field(default=None, min_length=2, max_length=120)
    mobile_number: Optional[str] = Field(default=None, min_length=7, max_length=20)
    family_details: Optional[str] = Field(default=None, max_length=500)
    preferred_language: Optional[Literal["en", "ta", "hi"]] = None


@router.put("/api/events/{event_id}/guests/{guest_id}")
def update_guest_record(
    event_id: str,
    guest_id: str,
    payload: GuestUpdateRequest,
    org: Organizer = Depends(get_current_organizer),
    db: Session = Depends(get_db),
):
    evt = db.query(Event).filter(Event.id == event_id).first()
    if not evt or evt.organizer_id != org.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")
    guest = db.query(Guest).filter(Guest.id == guest_id, Guest.event_id == event_id).first()
    if not guest:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Guest not found")

    if payload.full_name is not None:
        guest.full_name = payload.full_name.strip()
    if payload.mobile_number is not None:
        norm_mobile = _normalize_mobile(payload.mobile_number)
        if len(norm_mobile) < 7:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Valid mobile number required")
        dup = (
            db.query(Guest)
            .filter(Guest.event_id == event_id, Guest.mobile_number == norm_mobile, Guest.id != guest_id)
            .first()
        )
        if dup:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Another guest already uses this mobile number")
        guest.mobile_number = norm_mobile
    if payload.family_details is not None:
        guest.family_details = payload.family_details.strip()
    if payload.preferred_language is not None:
        guest.preferred_language = payload.preferred_language

    write_audit_log(
        db, "ORGANIZER", org.id, "UPDATE_GUEST",
        f"Updated guest {guest.full_name} ({guest.id})", event_id=event_id,
    )
    db.commit()
    db.refresh(guest)
    return {
        "id": guest.id,
        "full_name": guest.full_name,
        "mobile_number": guest.mobile_number,
        "family_details": guest.family_details,
        "preferred_language": guest.preferred_language,
        "status": guest.status,
    }


@router.delete("/api/events/{event_id}/guests/{guest_id}")
def delete_guest_record(
    event_id: str,
    guest_id: str,
    org: Organizer = Depends(get_current_organizer),
    db: Session = Depends(get_db),
):
    from app.models.entities import Attendance, Notification, SeatAssignment
    from app.models.thank_you_winter import ThankYouDelivery

    evt = db.query(Event).filter(Event.id == event_id).first()
    if not evt or evt.organizer_id != org.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")
    guest = db.query(Guest).filter(Guest.id == guest_id, Guest.event_id == event_id).first()
    if not guest:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Guest not found")

    guest_name = guest.full_name
    released = release_seats_for_guest(db, event_id, guest_id)
    db.query(SeatAssignment).filter(SeatAssignment.guest_id == guest_id).delete()
    db.query(Notification).filter(Notification.guest_id == guest_id).delete()
    db.query(Attendance).filter(Attendance.guest_id == guest_id).delete()
    db.query(ThankYouDelivery).filter(ThankYouDelivery.guest_id == guest_id).delete()
    db.delete(guest)
    write_audit_log(
        db, "ORGANIZER", org.id, "DELETE_GUEST",
        f"Deleted guest {guest_name} ({guest_id}); released {released} seat(s)", event_id=event_id,
    )
    db.commit()
    return {"deleted": True, "id": guest_id, "released_seats": released}


def _ensure_first_login_welcomes(
    db: Session,
    guest: Guest,
    evt: Event,
    seating: Dict[str, Any],
) -> None:
    """Deliver personalized & common welcome messages once on first Guest login."""
    if guest.first_login_at is not None and guest.personalized_welcome_sent:
        return

    now = datetime.now(timezone.utc)
    if guest.first_login_at is None:
        guest.first_login_at = now

    # Build couple display respecting primary_wedding_person selection
    if (evt.primary_wedding_person or "BRIDE").upper() == "GROOM":
        couple_str = f"{evt.groom_name} & {evt.bride_name}"
    else:
        couple_str = f"{evt.bride_name} & {evt.groom_name}"

    if seating["assignments"]:
        seat_text = (
            f"Your assigned seating is {seating['primary_table']}, "
            f"Seats {', '.join(seating['seat_labels'])}."
        )
    else:
        seat_text = "Your seating assignment is currently being finalized by the organizer."

    personalized_text = (
        f"Welcome, {guest.full_name}!\n\n"
        f"We are delighted to welcome you to {evt.name} celebrating the wedding of {couple_str} "
        f"on {evt.event_date} at {evt.venue_name}.\n\n"
        f"{seat_text}\n\n"
        f"We hope you enjoy this special occasion!"
    )

    existing_pers = (
        db.query(GuestWelcomeDelivery)
        .filter(
            GuestWelcomeDelivery.event_id == evt.id,
            GuestWelcomeDelivery.guest_id == guest.id,
            GuestWelcomeDelivery.welcome_type == "PERSONALIZED",
        )
        .first()
    )
    if not existing_pers:
        db.add(
            GuestWelcomeDelivery(
                id=f"WLC{uuid.uuid4().hex[:10].upper()}",
                event_id=evt.id,
                guest_id=guest.id,
                welcome_type="PERSONALIZED",
                message_text=personalized_text,
                delivered_at=now,
            )
        )
    guest.personalized_welcome_sent = True

    if evt.auto_welcome_enabled and (evt.common_welcome_message or "").strip():
        existing_common = (
            db.query(GuestWelcomeDelivery)
            .filter(
                GuestWelcomeDelivery.event_id == evt.id,
                GuestWelcomeDelivery.guest_id == guest.id,
                GuestWelcomeDelivery.welcome_type == "COMMON",
            )
            .first()
        )
        if not existing_common:
            db.add(
                GuestWelcomeDelivery(
                    id=f"WLC{uuid.uuid4().hex[:10].upper()}",
                    event_id=evt.id,
                    guest_id=guest.id,
                    welcome_type="COMMON",
                    message_text=evt.common_welcome_message.strip(),
                    delivered_at=now,
                )
            )
        guest.common_welcome_sent = True

    db.commit()


# ---------------------------------------------------------------------------
# Authenticated Guest Portal Endpoints
# ---------------------------------------------------------------------------
@router.get("/api/guest/dashboard")
def get_guest_dashboard(
    guest: Guest = Depends(get_current_guest),
    db: Session = Depends(get_db),
):
    evt = db.query(Event).filter(Event.id == guest.event_id).first()
    seating = _build_guest_seat_summary(db, guest.id)

    if evt:
        _ensure_first_login_welcomes(db, guest, evt, seating)

    welcomes = (
        db.query(GuestWelcomeDelivery)
        .filter(
            GuestWelcomeDelivery.guest_id == guest.id,
            GuestWelcomeDelivery.event_id == guest.event_id,
        )
        .order_by(GuestWelcomeDelivery.delivered_at.asc())
        .all()
    )

    unread_count = (
        db.query(Notification)
        .filter(
            Notification.guest_id == guest.id,
            Notification.status != "READ",
        )
        .count()
    )
    try:
        schedule = json.loads(evt.schedule_json or "[]") if evt else []
    except json.JSONDecodeError:
        schedule = []

    return {
        "guest": {
            "id": guest.id,
            "full_name": guest.full_name,
            "mobile_number": guest.mobile_number,
            "attendee_count": guest.attendee_count,
            "family_details": guest.family_details,
            "preferred_language": guest.preferred_language,
            "status": guest.status,
            "first_login_at": guest.first_login_at.isoformat() if guest.first_login_at else None,
            "registered_at": guest.registered_at.isoformat(),
        },
        "event": {
            "id": evt.id,
            "name": evt.name,
            "bride_name": evt.bride_name,
            "groom_name": evt.groom_name,
            "bride_father_name": evt.bride_father_name,
            "bride_mother_name": evt.bride_mother_name,
            "groom_father_name": evt.groom_father_name,
            "groom_mother_name": evt.groom_mother_name,
            "primary_wedding_person": evt.primary_wedding_person,
            "event_date": evt.event_date,
            "event_time": evt.event_time,
            "venue_name": evt.venue_name,
            "venue_address": evt.venue_address,
            "description": evt.description,
            "schedule": schedule,
            "weather_status": evt.weather_status,
            "weather_temp_c": evt.weather_temp_c,
        } if evt else None,
        "seating": seating,
        "welcome_messages": [
            {
                "id": w.id,
                "welcome_type": w.welcome_type,
                "message_text": w.message_text,
                "is_read": w.is_read,
                "delivered_at": w.delivered_at.isoformat(),
            }
            for w in welcomes
        ],
        "unread_count": unread_count,
    }


@router.get("/api/guest/announcements")
def get_guest_announcements(
    guest: Guest = Depends(get_current_guest),
    db: Session = Depends(get_db),
):
    from app.services.adapters import render_personalized_message

    evt = db.query(Event).filter(Event.id == guest.event_id).first()
    notifs = (
        db.query(Notification)
        .filter(Notification.guest_id == guest.id, Notification.event_id == guest.event_id)
        .order_by(Notification.created_at.desc())
        .all()
    )
    notif_by_ann = {n.announcement_id: n for n in notifs}

    all_anns = (
        db.query(Announcement)
        .filter(Announcement.event_id == guest.event_id)
        .order_by(Announcement.created_at.desc())
        .all()
    )

    seating = None
    items = []
    for ann in all_anns:
        n = notif_by_ann.get(ann.id)
        if n is None and evt is not None:
            if seating is None:
                seating = _build_guest_seat_summary(db, guest.id)
            rendered = render_personalized_message(
                ann.message_template,
                guest_name=guest.full_name,
                table_number=seating["primary_table"],
                seat_numbers=", ".join(seating["seat_labels"]) or "Pending",
                event_name=evt.name,
                event_date=evt.event_date,
                event_time=evt.event_time,
            )
            n = Notification(
                id=f"NTF{uuid.uuid4().hex[:10].upper()}",
                event_id=evt.id,
                announcement_id=ann.id,
                guest_id=guest.id,
                rendered_message=rendered,
                status="DELIVERED",
                delivered_at=datetime.now(timezone.utc),
            )
            db.add(n)
            db.flush()

        voice_data = None
        if ann.voice_message_id:
            vm = db.query(VoiceMessage).filter(VoiceMessage.id == ann.voice_message_id).first()
            trn = (
                db.query(Transcription)
                .filter(Transcription.voice_message_id == ann.voice_message_id)
                .first()
            )
            org_row = db.query(Organizer).filter(Organizer.id == ann.organizer_id).first()
            if vm:
                voice_data = {
                    "id": vm.id,
                    "audio_url": f"/api/media/voice/{vm.file_path}",
                    "original_filename": vm.original_filename,
                    "duration_seconds": vm.duration_seconds,
                    "original_language": vm.original_language,
                    "transcription_status": vm.transcription_status,
                    "organizer_name": org_row.full_name if org_row else "Event Organizer",
                    "transcript": trn.text if trn else "",
                    "is_demo_transcript": trn.is_demo_transcript if trn else True,
                    "transcript_provider": trn.provider if trn else "demo_manual",
                }
        translations = (
            db.query(Translation).filter(Translation.announcement_id == ann.id).all()
        )
        items.append({
            "notification_id": n.id,
            "announcement_id": ann.id,
            "title": ann.title,
            "category": ann.category,
            "message": n.rendered_message,
            "status": n.status,
            "is_personalized": ann.is_personalized,
            "is_demo": ann.is_demo,
            "created_at": ann.created_at.isoformat(),
            "voice": voice_data,
            "translations": [
                {
                    "target_language": t.target_language,
                    "translated_text": t.translated_text,
                    "provider": t.provider,
                    "is_demo_translation": t.is_demo_translation,
                }
                for t in translations
            ],
        })
    db.commit()
    return {"announcements": items}


@router.post("/api/guest/notifications/{notification_id}/read")
def mark_guest_notification_read(
    notification_id: str,
    guest: Guest = Depends(get_current_guest),
    db: Session = Depends(get_db),
):
    n = (
        db.query(Notification)
        .filter(Notification.id == notification_id, Notification.guest_id == guest.id)
        .first()
    )
    if not n:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Notification not found")
    n.status = "READ"
    n.read_at = datetime.now(timezone.utc)
    db.commit()
    return {"id": n.id, "status": n.status}
