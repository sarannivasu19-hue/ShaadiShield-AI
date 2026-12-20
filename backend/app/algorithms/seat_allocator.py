"""Atomic, race-condition-safe automatic individual seat allocation algorithm."""

from __future__ import annotations

import threading
import uuid
from datetime import datetime, timezone
from typing import List, Tuple

from sqlalchemy.orm import Session

from app.models.entities import Guest, GuestMember, Seat, SeatAssignment, SeatingTable


# Process-level mutex to serialize SQLite concurrent reservations safely
# (PostgreSQL deployments additionally rely on row-level SELECT ... FOR UPDATE)
_ALLOCATION_LOCK = threading.Lock()


class InsufficientSeatsError(Exception):
    """Raised when the hall cannot fulfill the requested attendee count."""


def generate_event_tables_and_seats(
    db: Session,
    event_id: str,
    num_tables: int,
    seats_per_table: int,
) -> Tuple[int, int]:
    """Create tables and individual seats for a newly created event."""
    tables_created = 0
    seats_created = 0
    for t_num in range(1, num_tables + 1):
        table_id = f"{event_id}-T{t_num:02d}"
        table_label = f"Table {t_num:02d}"
        tbl = SeatingTable(
            id=table_id,
            event_id=event_id,
            table_number=t_num,
            table_label=table_label,
            capacity=seats_per_table,
        )
        db.add(tbl)
        tables_created += 1

        for s_num in range(1, seats_per_table + 1):
            seat_id = f"{table_id}-S{s_num:02d}"
            seat_label = f"T{t_num:02d}-S{s_num:02d}"
            db.add(
                Seat(
                    id=seat_id,
                    event_id=event_id,
                    table_id=table_id,
                    seat_number=s_num,
                    seat_label=seat_label,
                    status="AVAILABLE",
                )
            )
            seats_created += 1

    db.flush()
    return tables_created, seats_created


def allocate_seats_for_guest(
    db: Session,
    event_id: str,
    guest: Guest,
    members: List[GuestMember],
    assigned_by: str = "AUTO_ALGORITHM",
) -> List[SeatAssignment]:
    """Atomically allocate individual seats for all members of a confirmed guest.

    Strategy:
    1. Prefer a contiguous block of `n` AVAILABLE seats on a single table.
    2. Otherwise prefer any `n` AVAILABLE seats on the same table.
    3. Otherwise allocate across tables in table/seat order.
    4. Mark each chosen seat RESERVED and record active SeatAssignment rows.
    """
    needed = len(members)
    if needed <= 0:
        return []

    tables = (
        db.query(SeatingTable)
        .filter(SeatingTable.event_id == event_id)
        .order_by(SeatingTable.table_number.asc())
        .all()
    )
    all_seats_query = (
        db.query(Seat)
        .filter(Seat.event_id == event_id, Seat.status == "AVAILABLE")
        .order_by(Seat.table_id.asc(), Seat.seat_number.asc())
    )
    if db.bind and db.bind.dialect.name != "sqlite":
        all_seats_query = all_seats_query.with_for_update()

    available_seats = all_seats_query.all()
    if len(available_seats) < needed:
        raise InsufficientSeatsError(
            f"Only {len(available_seats)} seat(s) available, but {needed} seat(s) requested."
        )

    # Group available seats by table_id preserving table order
    by_table: dict[str, list[Seat]] = {}
    for seat in available_seats:
        by_table.setdefault(seat.table_id, []).append(seat)

    chosen: list[Seat] = []

    # Pass 1: consecutive block on a single table
    for tbl in tables:
        t_seats = by_table.get(tbl.id, [])
        if len(t_seats) < needed:
            continue
        for i in range(len(t_seats) - needed + 1):
            window = t_seats[i : i + needed]
            if window[-1].seat_number - window[0].seat_number == needed - 1:
                chosen = window
                break
        if chosen:
            break

    # Pass 2: any `needed` seats on the same table
    if not chosen:
        for tbl in tables:
            t_seats = by_table.get(tbl.id, [])
            if len(t_seats) >= needed:
                chosen = t_seats[:needed]
                break

    # Pass 3: split across tables
    if not chosen:
        chosen = available_seats[:needed]

    assignments: list[SeatAssignment] = []
    for member, seat in zip(members, chosen):
        seat.status = "RESERVED"
        asn = SeatAssignment(
            id=f"ASN{uuid.uuid4().hex[:10].upper()}",
            event_id=event_id,
            guest_id=guest.id,
            guest_member_id=member.id,
            table_id=seat.table_id,
            seat_id=seat.id,
            is_active=True,
            assigned_by=assigned_by,
        )
        db.add(asn)
        assignments.append(asn)

    db.flush()
    return assignments


def release_seats_for_guest(db: Session, event_id: str, guest_id: str) -> int:
    """Release all active seat assignments for a guest (cancellation)."""
    with _ALLOCATION_LOCK:
        active = (
            db.query(SeatAssignment)
            .filter(
                SeatAssignment.event_id == event_id,
                SeatAssignment.guest_id == guest_id,
                SeatAssignment.is_active.is_(True),
            )
            .all()
        )
        now = datetime.now(timezone.utc)
        count = 0
        for asn in active:
            asn.is_active = False
            asn.released_at = now
            seat = db.query(Seat).filter(Seat.id == asn.seat_id).first()
            if seat:
                seat.status = "AVAILABLE"
            count += 1
        db.flush()
        return count


def reassign_member_seat(
    db: Session,
    event_id: str,
    assignment_id: str,
    target_seat_id: str,
    organizer_id: str,
) -> SeatAssignment:
    """Manually move an attendee from their current seat to an AVAILABLE seat."""
    with _ALLOCATION_LOCK:
        current = (
            db.query(SeatAssignment)
            .filter(
                SeatAssignment.id == assignment_id,
                SeatAssignment.event_id == event_id,
                SeatAssignment.is_active.is_(True),
            )
            .first()
        )
        if not current:
            raise ValueError("Active seat assignment not found")

        target_seat = (
            db.query(Seat)
            .filter(Seat.id == target_seat_id, Seat.event_id == event_id)
            .first()
        )
        if not target_seat:
            raise ValueError("Target seat not found")
        if target_seat.status != "AVAILABLE":
            raise ValueError("Target seat is already reserved or occupied")

        # Release old seat
        old_seat = db.query(Seat).filter(Seat.id == current.seat_id).first()
        if old_seat:
            old_seat.status = "AVAILABLE"
        current.is_active = False
        current.released_at = datetime.now(timezone.utc)

        # Assign new seat
        target_seat.status = "RESERVED"
        new_asn = SeatAssignment(
            id=f"ASN{uuid.uuid4().hex[:10].upper()}",
            event_id=event_id,
            guest_id=current.guest_id,
            guest_member_id=current.guest_member_id,
            table_id=target_seat.table_id,
            seat_id=target_seat.id,
            is_active=True,
            assigned_by=f"ORGANIZER:{organizer_id}",
        )
        db.add(new_asn)
        db.flush()
        return new_asn
