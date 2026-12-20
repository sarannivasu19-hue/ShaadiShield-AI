"""Private TEXT-ONLY chat between Guests and the Event Organizer."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.guests import _build_guest_seat_summary
from app.database.session import get_db
from app.middleware.security import (
    get_current_guest,
    get_current_organizer,
    write_audit_log,
)
from app.models.entities import (
    Event,
    Guest,
    Organizer,
    PrivateConversation,
    PrivateMessage,
)
from app.schemas import PrivateMessageCreateRequest
from app.websocket.manager import ws_manager

router = APIRouter(tags=["Private Guest-to-Organizer Chat"])


def _serialize_message(m: PrivateMessage) -> Dict[str, Any]:
    return {
        "id": m.id,
        "conversation_id": m.conversation_id,
        "event_id": m.event_id,
        "sender_role": m.sender_role,
        "sender_id": m.sender_id,
        "message_text": m.message_text,
        "status": m.status,
        "is_read_by_organizer": m.is_read_by_organizer,
        "is_read_by_guest": m.is_read_by_guest,
        "created_at": m.created_at.isoformat(),
    }


def _get_or_create_conversation(
    db: Session, evt: Event, guest: Guest
) -> PrivateConversation:
    conv = (
        db.query(PrivateConversation)
        .filter(
            PrivateConversation.event_id == evt.id,
            PrivateConversation.guest_id == guest.id,
        )
        .first()
    )
    if not conv:
        conv = PrivateConversation(
            id=f"CNV{uuid.uuid4().hex[:10].upper()}",
            event_id=evt.id,
            guest_id=guest.id,
            organizer_id=evt.organizer_id,
            last_message_preview="",
            last_message_at=datetime.now(timezone.utc),
            organizer_unread_count=0,
            guest_unread_count=0,
        )
        db.add(conv)
        db.flush()
    return conv


# ---------------------------------------------------------------------------
# Guest Endpoints (strictly isolated to own conversation)
# ---------------------------------------------------------------------------
@router.get("/api/guest/chat")
def get_guest_private_chat(
    guest: Guest = Depends(get_current_guest),
    db: Session = Depends(get_db),
):
    evt = db.query(Event).filter(Event.id == guest.event_id).first()
    if not evt:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Event not found")

    conv = _get_or_create_conversation(db, evt, guest)
    messages = (
        db.query(PrivateMessage)
        .filter(PrivateMessage.conversation_id == conv.id)
        .order_by(PrivateMessage.created_at.asc())
        .all()
    )

    # Mark organizer replies as read by guest
    changed = False
    for m in messages:
        if m.sender_role == "ORGANIZER" and not m.is_read_by_guest:
            m.is_read_by_guest = True
            m.status = "READ"
            changed = True
    if conv.guest_unread_count > 0:
        conv.guest_unread_count = 0
        changed = True
    if changed:
        db.commit()

    return {
        "conversation_id": conv.id,
        "event_id": evt.id,
        "event_name": evt.name,
        "messages": [_serialize_message(m) for m in messages],
    }


@router.get("/api/guest/chat/{conversation_id}")
def get_guest_conversation_by_id(
    conversation_id: str,
    guest: Guest = Depends(get_current_guest),
    db: Session = Depends(get_db),
):
    """Explicitly enforce Guest ownership if a Guest tries to access another conversation ID."""
    conv = db.query(PrivateConversation).filter(PrivateConversation.id == conversation_id).first()
    if not conv or conv.guest_id != guest.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied. Guests can only view their own conversation.",
        )
    messages = (
        db.query(PrivateMessage)
        .filter(PrivateMessage.conversation_id == conv.id)
        .order_by(PrivateMessage.created_at.asc())
        .all()
    )
    return {
        "conversation_id": conv.id,
        "messages": [_serialize_message(m) for m in messages],
    }


@router.post("/api/guest/chat", status_code=status.HTTP_201_CREATED)
async def send_guest_private_message(
    payload: PrivateMessageCreateRequest,
    guest: Guest = Depends(get_current_guest),
    db: Session = Depends(get_db),
):
    evt = db.query(Event).filter(Event.id == guest.event_id).first()
    if not evt:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Event not found")

    text = payload.message_text.strip()
    if not text:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Message cannot be empty")

    now = datetime.now(timezone.utc)
    conv = _get_or_create_conversation(db, evt, guest)
    msg = PrivateMessage(
        id=f"MSG{uuid.uuid4().hex[:10].upper()}",
        conversation_id=conv.id,
        event_id=evt.id,
        sender_role="GUEST",
        sender_id=guest.id,
        message_text=text,
        status="SENT",
        is_read_by_organizer=False,
        is_read_by_guest=True,
        created_at=now,
    )
    db.add(msg)
    conv.last_message_preview = text[:240]
    conv.last_message_at = now
    conv.organizer_unread_count = int(conv.organizer_unread_count or 0) + 1

    write_audit_log(
        db, "GUEST", guest.id, "PRIVATE_CHAT_SEND",
        f"Guest sent private message in {conv.id}", event_id=evt.id,
    )
    db.commit()

    serialized = _serialize_message(msg)
    delivered = await ws_manager.send_to_organizer(
        evt.id,
        evt.organizer_id,
        {
            "type": "PRIVATE_MESSAGE",
            "conversation_id": conv.id,
            "guest_id": guest.id,
            "guest_name": guest.full_name,
            "message": serialized,
        },
    )
    if delivered:
        msg.status = "DELIVERED"
        db.commit()
        serialized = _serialize_message(msg)

    return {"conversation_id": conv.id, "message": serialized}


# ---------------------------------------------------------------------------
# Organizer Inbox Endpoints (strictly isolated to owned events)
# ---------------------------------------------------------------------------
def _require_owned_event(db: Session, event_id: str, organizer_id: str) -> Event:
    evt = db.query(Event).filter(Event.id == event_id).first()
    if not evt or evt.organizer_id != organizer_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")
    return evt


@router.get("/api/events/{event_id}/messages")
def list_organizer_inbox(
    event_id: str,
    org: Organizer = Depends(get_current_organizer),
    db: Session = Depends(get_db),
):
    evt = _require_owned_event(db, event_id, org.id)
    convs = (
        db.query(PrivateConversation)
        .filter(PrivateConversation.event_id == evt.id)
        .order_by(PrivateConversation.last_message_at.desc())
        .all()
    )

    items: List[Dict[str, Any]] = []
    total_unread = 0
    for c in convs:
        guest = db.query(Guest).filter(Guest.id == c.guest_id).first()
        if not guest:
            continue
        seating = _build_guest_seat_summary(db, guest.id)
        unread = int(c.organizer_unread_count or 0)
        total_unread += unread
        items.append({
            "conversation_id": c.id,
            "event_id": evt.id,
            "event_name": evt.name,
            "guest_id": guest.id,
            "guest_name": guest.full_name,
            "mobile_number": guest.mobile_number,
            "table_number": seating["primary_table"],
            "seat_numbers": seating["seat_labels"],
            "latest_message": c.last_message_preview,
            "last_message_at": c.last_message_at.isoformat(),
            "unread_count": unread,
        })

    return {"conversations": items, "total_unread": total_unread}


@router.get("/api/events/{event_id}/messages/{conversation_id}")
def get_organizer_conversation(
    event_id: str,
    conversation_id: str,
    org: Organizer = Depends(get_current_organizer),
    db: Session = Depends(get_db),
):
    evt = _require_owned_event(db, event_id, org.id)
    conv = (
        db.query(PrivateConversation)
        .filter(
            PrivateConversation.id == conversation_id,
            PrivateConversation.event_id == evt.id,
        )
        .first()
    )
    if not conv:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Conversation not found")

    guest = db.query(Guest).filter(Guest.id == conv.guest_id).first()
    seating = _build_guest_seat_summary(db, guest.id) if guest else {"primary_table": "-", "seat_labels": []}
    messages = (
        db.query(PrivateMessage)
        .filter(PrivateMessage.conversation_id == conv.id)
        .order_by(PrivateMessage.created_at.asc())
        .all()
    )

    changed = False
    for m in messages:
        if m.sender_role == "GUEST" and not m.is_read_by_organizer:
            m.is_read_by_organizer = True
            m.status = "READ"
            changed = True
    if conv.organizer_unread_count > 0:
        conv.organizer_unread_count = 0
        changed = True
    if changed:
        db.commit()

    return {
        "conversation_id": conv.id,
        "event_id": evt.id,
        "event_name": evt.name,
        "guest": {
            "id": guest.id,
            "full_name": guest.full_name,
            "mobile_number": guest.mobile_number,
            "table_number": seating["primary_table"],
            "seat_numbers": seating["seat_labels"],
        } if guest else None,
        "messages": [_serialize_message(m) for m in messages],
    }


@router.post("/api/events/{event_id}/messages/{conversation_id}/reply", status_code=status.HTTP_201_CREATED)
async def reply_to_guest(
    event_id: str,
    conversation_id: str,
    payload: PrivateMessageCreateRequest,
    org: Organizer = Depends(get_current_organizer),
    db: Session = Depends(get_db),
):
    evt = _require_owned_event(db, event_id, org.id)
    conv = (
        db.query(PrivateConversation)
        .filter(
            PrivateConversation.id == conversation_id,
            PrivateConversation.event_id == evt.id,
        )
        .first()
    )
    if not conv:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Conversation not found")

    text = payload.message_text.strip()
    if not text:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Reply cannot be empty")

    now = datetime.now(timezone.utc)
    msg = PrivateMessage(
        id=f"MSG{uuid.uuid4().hex[:10].upper()}",
        conversation_id=conv.id,
        event_id=evt.id,
        sender_role="ORGANIZER",
        sender_id=org.id,
        message_text=text,
        status="SENT",
        is_read_by_organizer=True,
        is_read_by_guest=False,
        created_at=now,
    )
    db.add(msg)
    conv.last_message_preview = text[:240]
    conv.last_message_at = now
    conv.guest_unread_count = int(conv.guest_unread_count or 0) + 1
    conv.organizer_unread_count = 0

    write_audit_log(
        db, "ORGANIZER", org.id, "PRIVATE_CHAT_REPLY",
        f"Organizer replied in {conv.id}", event_id=evt.id,
    )
    db.commit()

    serialized = _serialize_message(msg)
    delivered = await ws_manager.send_to_guest(
        evt.id,
        conv.guest_id,
        {
            "type": "PRIVATE_MESSAGE",
            "conversation_id": conv.id,
            "message": serialized,
        },
    )
    if delivered:
        msg.status = "DELIVERED"
        db.commit()
        serialized = _serialize_message(msg)

    return {"conversation_id": conv.id, "message": serialized}


@router.post("/api/events/{event_id}/messages/{conversation_id}/read")
def mark_conversation_read(
    event_id: str,
    conversation_id: str,
    org: Organizer = Depends(get_current_organizer),
    db: Session = Depends(get_db),
):
    evt = _require_owned_event(db, event_id, org.id)
    conv = (
        db.query(PrivateConversation)
        .filter(
            PrivateConversation.id == conversation_id,
            PrivateConversation.event_id == evt.id,
        )
        .first()
    )
    if not conv:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Conversation not found")

    conv.organizer_unread_count = 0
    for m in (
        db.query(PrivateMessage)
        .filter(PrivateMessage.conversation_id == conv.id, PrivateMessage.sender_role == "GUEST")
        .all()
    ):
        m.is_read_by_organizer = True
        m.status = "READ"
    db.commit()
    return {"conversation_id": conv.id, "unread_count": 0}
