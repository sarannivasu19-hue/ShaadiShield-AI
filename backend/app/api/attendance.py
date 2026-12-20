"""Attendance check-in, reports, and audit logs."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.api.guests import _build_guest_seat_summary
from app.database.session import get_db
from app.middleware.security import get_current_organizer, write_audit_log
from app.models.entities import (
    Attendance,
    AuditLog,
    Event,
    Guest,
    Invitation,
    Organizer,
    Seat,
    SeatAssignment,
)
from app.schemas import CheckInRequest

router = APIRouter(prefix="/api/events/{event_id}", tags=["Attendance & Reports"])


def _require_event(db: Session, event_id: str, org_id: str) -> Event:
    evt = db.query(Event).filter(Event.id == event_id).first()
    if not evt or evt.organizer_id != org_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")
    return evt


@router.get("/attendance")
def get_attendance_overview(
    event_id: str,
    search: str = Query(default=""),
    org: Organizer = Depends(get_current_organizer),
    db: Session = Depends(get_db),
):
    evt = _require_event(db, event_id, org.id)
    q = db.query(Guest).filter(Guest.event_id == evt.id, Guest.status != "CANCELLED")
    if search.strip():
        term = f"%{search.strip()}%"
        q = q.filter((Guest.full_name.ilike(term)) | (Guest.mobile_number.ilike(term)))

    guests = q.order_by(Guest.full_name.asc()).all()
    invited_count = db.query(Invitation).filter(Invitation.event_id == evt.id).count()
    confirmed_groups = db.query(Guest).filter(Guest.event_id == evt.id, Guest.status == "CONFIRMED").count()
    checked_in_groups = db.query(Guest).filter(Guest.event_id == evt.id, Guest.status == "CHECKED_IN").count()
    total_checked_in_attendees = (
        db.query(func.coalesce(func.sum(Attendance.checked_in_count), 0))
        .filter(Attendance.event_id == evt.id)
        .scalar()
        or 0
    )

    rows = []
    for g in guests:
        att = db.query(Attendance).filter(Attendance.event_id == evt.id, Attendance.guest_id == g.id).first()
        seating = _build_guest_seat_summary(db, g.id)
        rows.append({
            "guest_id": g.id,
            "full_name": g.full_name,
            "mobile_number": g.mobile_number,
            "attendee_count": g.attendee_count,
            "status": g.status,
            "primary_table": seating["primary_table"],
            "seat_labels": seating["seat_labels"],
            "checked_in": att is not None,
            "checked_in_at": att.checked_in_at.isoformat() if att else None,
        })

    return {
        "stats": {
            "invited": invited_count,
            "confirmed_waiting": confirmed_groups,
            "checked_in_groups": checked_in_groups,
            "checked_in_attendees": int(total_checked_in_attendees),
        },
        "guests": rows,
    }


@router.post("/attendance/{guest_id}/checkin")
def check_in_guest(
    event_id: str,
    guest_id: str,
    payload: CheckInRequest = CheckInRequest(),
    org: Organizer = Depends(get_current_organizer),
    db: Session = Depends(get_db),
):
    evt = _require_event(db, event_id, org.id)
    guest = db.query(Guest).filter(Guest.id == guest_id, Guest.event_id == evt.id).first()
    if not guest:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Guest not found")

    existing = (
        db.query(Attendance)
        .filter(Attendance.event_id == evt.id, Attendance.guest_id == guest.id)
        .first()
    )
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This Guest has already been checked in.",
        )

    count = payload.checked_in_count or guest.attendee_count
    att = Attendance(
        id=f"ATT{uuid.uuid4().hex[:8].upper()}",
        event_id=evt.id,
        guest_id=guest.id,
        checked_in_count=count,
        checked_in_by=org.id,
        checked_in_at=datetime.now(timezone.utc),
    )
    db.add(att)
    guest.status = "CHECKED_IN"

    # Mark assigned seats OCCUPIED
    for asn in (
        db.query(SeatAssignment)
        .filter(SeatAssignment.guest_id == guest.id, SeatAssignment.is_active.is_(True))
        .all()
    ):
        seat = db.query(Seat).filter(Seat.id == asn.seat_id).first()
        if seat:
            seat.status = "OCCUPIED"

    write_audit_log(
        db, "ORGANIZER", org.id, "CHECK_IN",
        f"Checked in {guest.full_name} ({count} attendee(s))", event_id=evt.id,
    )
    db.commit()
    return {
        "checked_in": True,
        "guest_id": guest.id,
        "checked_in_count": count,
        "checked_in_at": att.checked_in_at.isoformat(),
    }


@router.get("/audit-logs")
def get_audit_logs(
    event_id: str,
    org: Organizer = Depends(get_current_organizer),
    db: Session = Depends(get_db),
):
    _require_event(db, event_id, org.id)
    logs = (
        db.query(AuditLog)
        .filter(AuditLog.event_id == event_id)
        .order_by(AuditLog.created_at.desc())
        .limit(50)
        .all()
    )
    return {
        "logs": [
            {
                "id": l.id,
                "actor_role": l.actor_role,
                "actor_id": l.actor_id,
                "action": l.action,
                "details": l.details,
                "created_at": l.created_at.isoformat(),
            }
            for l in logs
        ]
    }
