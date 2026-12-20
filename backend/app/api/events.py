"""Event management, single Event QR generation, summary KPIs, and invitations."""

from __future__ import annotations

import io
import json
import secrets
import uuid
from typing import Any, Dict

import qrcode
from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.algorithms.seat_allocator import generate_event_tables_and_seats
from app.config import get_settings
from app.database.session import get_db
from app.middleware.security import get_current_organizer, write_audit_log
from app.models.entities import (
    Announcement,
    Attendance,
    Event,
    Guest,
    Invitation,
    Organizer,
    Seat,
)
from app.schemas import EventCreateRequest, EventUpdateRequest, InvitationCreateRequest

router = APIRouter(prefix="/api/events", tags=["Events"])


def _get_owned_event(db: Session, event_id: str, organizer_id: str) -> Event:
    evt = db.query(Event).filter(Event.id == event_id).first()
    if not evt:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Event not found")
    if evt.organizer_id != organizer_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied for this event")
    return evt


def _serialize_event(evt: Event) -> Dict[str, Any]:
    settings = get_settings()
    reg_url = f"{settings.public_frontend_url}/register/{evt.id}?token={evt.qr_token}"
    try:
        schedule = json.loads(evt.schedule_json or "[]")
    except json.JSONDecodeError:
        schedule = []
    return {
        "id": evt.id,
        "organizer_id": evt.organizer_id,
        "name": evt.name,
        "bride_name": evt.bride_name,
        "groom_name": evt.groom_name,
        "bride_father_name": evt.bride_father_name,
        "bride_mother_name": evt.bride_mother_name,
        "groom_father_name": evt.groom_father_name,
        "groom_mother_name": evt.groom_mother_name,
        "primary_wedding_person": evt.primary_wedding_person or "BRIDE",
        "auto_welcome_enabled": bool(evt.auto_welcome_enabled),
        "common_welcome_message": evt.common_welcome_message or "",
        "event_date": evt.event_date,
        "end_date": evt.end_date,
        "duration_days": evt.duration_days or 1,
        "expected_guests": evt.expected_guests or evt.total_capacity,
        "expected_children": evt.expected_children or 0,
        "guests_requiring_accommodation": evt.guests_requiring_accommodation or 0,
        "guests_requiring_transport": evt.guests_requiring_transport or 0,
        "winter_mode_enabled": bool(evt.winter_mode_enabled),
        "location_details": evt.location_details or "",
        "event_time": evt.event_time,
        "venue_name": evt.venue_name,
        "venue_address": evt.venue_address,
        "total_capacity": evt.total_capacity,
        "num_tables": evt.num_tables,
        "seats_per_table": evt.seats_per_table,
        "description": evt.description,
        "schedule": schedule,
        "qr_token": evt.qr_token,
        "registration_url": reg_url,
        "weather_status": evt.weather_status,
        "weather_temp_c": evt.weather_temp_c,
        "weather_updated_at": evt.weather_updated_at.isoformat() if evt.weather_updated_at else None,
        "weather_source": evt.weather_source,
        "is_demo": evt.is_demo,
        "created_at": evt.created_at.isoformat(),
    }


@router.get("")
def list_events(
    org: Organizer = Depends(get_current_organizer),
    db: Session = Depends(get_db),
):
    events = (
        db.query(Event)
        .filter(Event.organizer_id == org.id)
        .order_by(Event.created_at.asc())
        .all()
    )
    return {"events": [_serialize_event(e) for e in events]}


@router.post("", status_code=status.HTTP_201_CREATED)
def create_event(
    payload: EventCreateRequest,
    org: Organizer = Depends(get_current_organizer),
    db: Session = Depends(get_db),
):
    total_cap = payload.num_tables * payload.seats_per_table
    # Generate sequential-looking unique Event ID
    existing_count = db.query(Event).count()
    evt_id = f"EVT{1001 + existing_count}"
    while db.query(Event).filter(Event.id == evt_id).first():
        evt_id = f"EVT{uuid.uuid4().hex[:5].upper()}"

    default_schedule = [
        {"time": payload.event_time, "title": "Guest Welcome & Check-In", "location": payload.venue_name},
        {"time": "Main Ceremony", "title": "Wedding Ceremony", "location": "Main Hall"},
        {"time": "Dining", "title": "Wedding Reception & Feast", "location": "Dining Hall"},
    ]
    schedule_list = (
        [item.model_dump() for item in payload.schedule] if payload.schedule else default_schedule
    )

    evt = Event(
        id=evt_id,
        organizer_id=org.id,
        name=payload.name.strip(),
        bride_name=payload.bride_name.strip(),
        groom_name=payload.groom_name.strip(),
        bride_father_name=payload.bride_father_name.strip() if payload.bride_father_name else None,
        bride_mother_name=payload.bride_mother_name.strip() if payload.bride_mother_name else None,
        groom_father_name=payload.groom_father_name.strip() if payload.groom_father_name else None,
        groom_mother_name=payload.groom_mother_name.strip() if payload.groom_mother_name else None,
        primary_wedding_person=payload.primary_wedding_person,
        event_date=payload.event_date,
        end_date=payload.end_date,
        duration_days=payload.duration_days,
        expected_guests=payload.expected_guests,
        expected_children=payload.expected_children,
        guests_requiring_accommodation=payload.guests_requiring_accommodation,
        guests_requiring_transport=payload.guests_requiring_transport,
        winter_mode_enabled=payload.winter_mode_enabled,
        location_details=payload.location_details,
        event_time=payload.event_time,
        venue_name=payload.venue_name.strip(),
        venue_address=payload.venue_address.strip(),
        total_capacity=total_cap,
        num_tables=payload.num_tables,
        seats_per_table=payload.seats_per_table,
        description=payload.description.strip(),
        schedule_json=json.dumps(schedule_list),
        qr_token=f"{evt_id.lower()}-{secrets.token_urlsafe(10)}",
        is_demo=False,
    )
    db.add(evt)
    db.flush()
    generate_event_tables_and_seats(db, evt.id, payload.num_tables, payload.seats_per_table)
    write_audit_log(
        db, "ORGANIZER", org.id, "CREATE_EVENT",
        f"Created event {evt.id} ({evt.name}) with {total_cap} seats", event_id=evt.id,
    )
    db.commit()
    db.refresh(evt)
    return _serialize_event(evt)


@router.get("/{event_id}")
def get_event(
    event_id: str,
    org: Organizer = Depends(get_current_organizer),
    db: Session = Depends(get_db),
):
    evt = _get_owned_event(db, event_id, org.id)
    return _serialize_event(evt)


@router.put("/{event_id}")
def update_event(
    event_id: str,
    payload: EventUpdateRequest,
    org: Organizer = Depends(get_current_organizer),
    db: Session = Depends(get_db),
):
    evt = _get_owned_event(db, event_id, org.id)
    updates = payload.model_dump(exclude_unset=True)
    if "schedule" in updates and updates["schedule"] is not None:
        evt.schedule_json = json.dumps(updates.pop("schedule"))
    for k, v in updates.items():
        setattr(evt, k, v)
    write_audit_log(db, "ORGANIZER", org.id, "UPDATE_EVENT", f"Updated {evt.id}", event_id=evt.id)
    db.commit()
    db.refresh(evt)
    return _serialize_event(evt)


@router.delete("/{event_id}")
def delete_event(
    event_id: str,
    org: Organizer = Depends(get_current_organizer),
    db: Session = Depends(get_db),
):
    from app.models.entities import SeatAssignment, Notification, AuditLog
    from app.models.thank_you_winter import ThankYouDelivery, ThankYouMessage, WinterPlaceRecommendation

    evt = _get_owned_event(db, event_id, org.id)
    evt_name = evt.name
    db.query(SeatAssignment).filter(SeatAssignment.event_id == event_id).delete()
    db.query(Notification).filter(Notification.event_id == event_id).delete()
    db.query(Attendance).filter(Attendance.event_id == event_id).delete()
    db.query(ThankYouDelivery).filter(ThankYouDelivery.event_id == event_id).delete()
    db.query(ThankYouMessage).filter(ThankYouMessage.event_id == event_id).delete()
    db.query(WinterPlaceRecommendation).filter(WinterPlaceRecommendation.event_id == event_id).delete()
    db.query(AuditLog).filter(AuditLog.event_id == event_id).delete()
    db.delete(evt)
    db.flush()
    write_audit_log(db, "ORGANIZER", org.id, "DELETE_EVENT", f"Deleted event {event_id} ({evt_name})")
    db.commit()
    return {"deleted": True, "id": event_id}


@router.get("/{event_id}/summary")
def get_event_summary(
    event_id: str,
    org: Organizer = Depends(get_current_organizer),
    db: Session = Depends(get_db),
):
    evt = _get_owned_event(db, event_id, org.id)
    total_invitations = db.query(Invitation).filter(Invitation.event_id == evt.id).count()
    pending_invitations = (
        db.query(Invitation)
        .filter(Invitation.event_id == evt.id, Invitation.status == "INVITED")
        .count()
    )
    confirmed_registrations = (
        db.query(Guest)
        .filter(Guest.event_id == evt.id, Guest.status.in_(["CONFIRMED", "CHECKED_IN"]))
        .count()
    )
    total_registered_attendees = (
        db.query(func.coalesce(func.sum(Guest.attendee_count), 0))
        .filter(Guest.event_id == evt.id, Guest.status.in_(["CONFIRMED", "CHECKED_IN"]))
        .scalar()
        or 0
    )
    total_checked_in_attendees = (
        db.query(func.coalesce(func.sum(Attendance.checked_in_count), 0))
        .filter(Attendance.event_id == evt.id)
        .scalar()
        or 0
    )
    checked_in_groups = (
        db.query(Guest).filter(Guest.event_id == evt.id, Guest.status == "CHECKED_IN").count()
    )
    available_seats = (
        db.query(Seat).filter(Seat.event_id == evt.id, Seat.status == "AVAILABLE").count()
    )
    allocated_seats = (
        db.query(Seat)
        .filter(Seat.event_id == evt.id, Seat.status.in_(["RESERVED", "OCCUPIED"]))
        .count()
    )
    occupied_seats = (
        db.query(Seat).filter(Seat.event_id == evt.id, Seat.status == "OCCUPIED").count()
    )
    total_announcements = db.query(Announcement).filter(Announcement.event_id == evt.id).count()

    return {
        "event": _serialize_event(evt),
        "metrics": {
            "total_invitations": total_invitations,
            "pending_invitations": pending_invitations,
            "confirmed_registrations": confirmed_registrations,
            "total_registered_attendees": int(total_registered_attendees),
            "checked_in_groups": checked_in_groups,
            "total_checked_in_attendees": int(total_checked_in_attendees),
            "not_yet_arrived_attendees": max(0, int(total_registered_attendees) - int(total_checked_in_attendees)),
            "available_seats": available_seats,
            "allocated_seats": allocated_seats,
            "occupied_seats": occupied_seats,
            "total_capacity": evt.total_capacity,
            "occupancy_pct": round((allocated_seats / max(1, evt.total_capacity)) * 100, 1),
            "total_announcements": total_announcements,
        },
    }


@router.get("/{event_id}/qr")
def get_event_qr_code(
    event_id: str,
    org: Organizer = Depends(get_current_organizer),
    db: Session = Depends(get_db),
):
    """Return single unique Event QR code PNG (encodes only event ID + token, zero Guest PII)."""
    evt = _get_owned_event(db, event_id, org.id)
    settings = get_settings()
    reg_url = f"{settings.public_frontend_url}/register/{evt.id}?token={evt.qr_token}"

    qr = qrcode.QRCode(version=1, error_correction=qrcode.constants.ERROR_CORRECT_M, box_size=10, border=3)
    qr.add_data(reg_url)
    qr.make(fit=True)
    img = qr.make_image(fill_color="#1E1B4B", back_color="#FFFFFF")

    buf = io.BytesIO()
    img.save(buf, format="PNG")
    buf.seek(0)
    return Response(
        content=buf.getvalue(),
        media_type="image/png",
        headers={"Content-Disposition": f'inline; filename="shaadishield-{evt.id}-qr.png"'},
    )


@router.get("/{event_id}/invitations")
def list_invitations(
    event_id: str,
    org: Organizer = Depends(get_current_organizer),
    db: Session = Depends(get_db),
):
    evt = _get_owned_event(db, event_id, org.id)
    invs = db.query(Invitation).filter(Invitation.event_id == evt.id).order_by(Invitation.created_at.desc()).all()
    return {
        "invitations": [
            {
                "id": i.id,
                "invitee_name": i.invitee_name,
                "mobile_number": i.mobile_number,
                "status": i.status,
                "expected_attendees": i.expected_attendees,
                "is_demo": i.is_demo,
            }
            for i in invs
        ]
    }


@router.post("/{event_id}/invitations", status_code=status.HTTP_201_CREATED)
def add_invitation(
    event_id: str,
    payload: InvitationCreateRequest,
    org: Organizer = Depends(get_current_organizer),
    db: Session = Depends(get_db),
):
    evt = _get_owned_event(db, event_id, org.id)
    inv = Invitation(
        id=f"INV{uuid.uuid4().hex[:8].upper()}",
        event_id=evt.id,
        invitee_name=payload.invitee_name.strip(),
        mobile_number=payload.mobile_number.strip() if payload.mobile_number else None,
        expected_attendees=payload.expected_attendees,
        status="INVITED",
    )
    db.add(inv)
    db.commit()
    return {
        "id": inv.id,
        "invitee_name": inv.invitee_name,
        "mobile_number": inv.mobile_number,
        "status": inv.status,
        "expected_attendees": inv.expected_attendees,
    }
