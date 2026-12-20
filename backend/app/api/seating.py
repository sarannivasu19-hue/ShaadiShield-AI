"""Visual seating layout & manual seat reassignment endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.algorithms.seat_allocator import reassign_member_seat
from app.database.session import get_db
from app.middleware.security import get_current_organizer, write_audit_log
from app.models.entities import (
    Event,
    Guest,
    GuestMember,
    Organizer,
    Seat,
    SeatAssignment,
    SeatingTable,
)
from app.schemas import ReassignSeatRequest

router = APIRouter(prefix="/api/events/{event_id}/seating", tags=["Seating"])


@router.get("")
def get_event_seating_map(
    event_id: str,
    org: Organizer = Depends(get_current_organizer),
    db: Session = Depends(get_db),
):
    evt = db.query(Event).filter(Event.id == event_id).first()
    if not evt or evt.organizer_id != org.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")

    tables = (
        db.query(SeatingTable)
        .filter(SeatingTable.event_id == evt.id)
        .order_by(SeatingTable.table_number.asc())
        .all()
    )
    active_assignments = {
        a.seat_id: a
        for a in db.query(SeatAssignment)
        .filter(SeatAssignment.event_id == evt.id, SeatAssignment.is_active.is_(True))
        .all()
    }
    guests_map = {g.id: g for g in db.query(Guest).filter(Guest.event_id == evt.id).all()}
    members_map = {m.id: m for m in db.query(GuestMember).filter(GuestMember.event_id == evt.id).all()}

    table_list = []
    for tbl in tables:
        seats = (
            db.query(Seat)
            .filter(Seat.table_id == tbl.id)
            .order_by(Seat.seat_number.asc())
            .all()
        )
        allocated = sum(1 for s in seats if s.status != "AVAILABLE")
        seat_items = []
        for s in seats:
            asn = active_assignments.get(s.id)
            guest = guests_map.get(asn.guest_id) if asn else None
            member = members_map.get(asn.guest_member_id) if asn else None
            seat_items.append({
                "id": s.id,
                "seat_number": s.seat_number,
                "seat_label": s.seat_label,
                "status": s.status,
                "assignment_id": asn.id if asn else None,
                "guest_id": guest.id if guest else None,
                "guest_name": guest.full_name if guest else None,
                "member_name": member.member_name if member else None,
            })

        table_list.append({
            "id": tbl.id,
            "table_number": tbl.table_number,
            "table_label": tbl.table_label,
            "capacity": tbl.capacity,
            "allocated": allocated,
            "available": tbl.capacity - allocated,
            "occupancy_pct": round((allocated / max(1, tbl.capacity)) * 100, 1),
            "seats": seat_items,
        })

    return {"event_id": evt.id, "tables": table_list}


@router.post("/reassign")
def manual_reassign_seat(
    event_id: str,
    payload: ReassignSeatRequest,
    org: Organizer = Depends(get_current_organizer),
    db: Session = Depends(get_db),
):
    evt = db.query(Event).filter(Event.id == event_id).first()
    if not evt or evt.organizer_id != org.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")

    try:
        new_asn = reassign_member_seat(
            db, event_id, payload.assignment_id, payload.target_seat_id, org.id
        )
        write_audit_log(
            db, "ORGANIZER", org.id, "REASSIGN_SEAT",
            f"Moved assignment {payload.assignment_id} to seat {payload.target_seat_id}",
            event_id=event_id,
        )
        db.commit()
    except ValueError as exc:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    return {"reassigned": True, "assignment_id": new_asn.id, "seat_id": new_asn.seat_id}
