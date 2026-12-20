"""Thank You & Winter Experience Recommendations API routes."""

from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Literal, Optional

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.middleware.security import (
    get_current_guest,
    get_current_organizer,
    write_audit_log,
)
from app.models.entities import Event, Guest, Organizer
from app.models.thank_you_winter import (
    ThankYouDelivery,
    ThankYouMessage,
    WinterPlaceRecommendation,
)
from app.services.adapters import S3StorageService
from app.websocket.manager import ws_manager

router = APIRouter(tags=["Thank You & Winter Experience"])

WINTER_CATEGORIES = [
    "Scenic viewpoints",
    "Gardens and parks",
    "Photography locations",
    "Nature attractions",
    "Lakeside locations",
    "Family-friendly attractions",
    "Cafés and restaurants",
    "Local sightseeing destinations",
]

WINTER_EXPERIENCE_TAGS = [
    "Morning photography",
    "Sunset photography",
    "Scenic nature walks",
    "Family outings",
    "Outdoor photography",
    "Cozy cafés",
    "Seasonal sightseeing",
]

ALLOWED_PHOTO_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".gif"}


class ThankYouCreateRequest(BaseModel):
    title: str = Field(default="Thank You for Celebrating With Us", min_length=2, max_length=180)
    message_text: str = Field(..., min_length=5, max_length=4000)
    bride_name: Optional[str] = Field(default=None, max_length=100)
    groom_name: Optional[str] = Field(default=None, max_length=100)
    photo_url: Optional[str] = Field(default=None, max_length=2000)
    target_mode: Literal["ALL", "SELECTED"] = "ALL"
    selected_guest_ids: List[str] = Field(default_factory=list)
    scheduled_for: Optional[str] = Field(default=None, max_length=40)
    organizer_approved: bool = True


class ThankYouUpdateRequest(BaseModel):
    title: Optional[str] = Field(default=None, min_length=2, max_length=180)
    message_text: Optional[str] = Field(default=None, min_length=5, max_length=4000)
    bride_name: Optional[str] = Field(default=None, max_length=100)
    groom_name: Optional[str] = Field(default=None, max_length=100)
    photo_url: Optional[str] = Field(default=None, max_length=2000)
    target_mode: Optional[Literal["ALL", "SELECTED"]] = None
    selected_guest_ids: Optional[List[str]] = None
    scheduled_for: Optional[str] = Field(default=None, max_length=40)
    organizer_approved: Optional[bool] = None


class ThankYouSendRequest(BaseModel):
    send_now: bool = True
    scheduled_for: Optional[str] = Field(default=None, max_length=40)


class WinterRecommendationCreateRequest(BaseModel):
    place_name: str = Field(..., min_length=2, max_length=180)
    category: str = Field(..., min_length=2, max_length=100)
    winter_experience_tag: str = Field(default="Seasonal sightseeing", max_length=100)
    photo_url: Optional[str] = Field(default=None, max_length=2000)
    description: str = Field(default="", max_length=2000)
    full_address: str = Field(default="", max_length=500)
    google_maps_url: str = Field(default="", max_length=1000)
    distance_from_venue: str = Field(default="", max_length=80)
    estimated_travel_time: str = Field(default="", max_length=80)
    suggested_visiting_time: str = Field(default="", max_length=120)
    opening_hours: str = Field(default="", max_length=160)
    transport_info: str = Field(default="", max_length=500)
    organizer_notes: str = Field(default="", max_length=1000)
    organizer_approved: bool = True


class WinterRecommendationUpdateRequest(BaseModel):
    place_name: Optional[str] = Field(default=None, min_length=2, max_length=180)
    category: Optional[str] = Field(default=None, min_length=2, max_length=100)
    winter_experience_tag: Optional[str] = Field(default=None, max_length=100)
    photo_url: Optional[str] = Field(default=None, max_length=2000)
    description: Optional[str] = Field(default=None, max_length=2000)
    full_address: Optional[str] = Field(default=None, max_length=500)
    google_maps_url: Optional[str] = Field(default=None, max_length=1000)
    distance_from_venue: Optional[str] = Field(default=None, max_length=80)
    estimated_travel_time: Optional[str] = Field(default=None, max_length=80)
    suggested_visiting_time: Optional[str] = Field(default=None, max_length=120)
    opening_hours: Optional[str] = Field(default=None, max_length=160)
    transport_info: Optional[str] = Field(default=None, max_length=500)
    organizer_notes: Optional[str] = Field(default=None, max_length=1000)
    organizer_approved: Optional[bool] = None


def _require_event(db: Session, event_id: str, org_id: str) -> Event:
    evt = db.query(Event).filter(Event.id == event_id).first()
    if not evt or evt.organizer_id != org_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")
    return evt


def render_thank_you_text(
    template: str,
    guest_name: str,
    bride_name: str,
    groom_name: str,
    event_name: str,
) -> str:
    return (
        template.replace("{guest_name}", guest_name)
        .replace("{bride_name}", bride_name)
        .replace("{groom_name}", groom_name)
        .replace("{event_name}", event_name)
    )


def _sample_thank_you_template(evt: Event) -> str:
    return (
        f"Dear {{guest_name}},\n\n"
        f"Thank you from the bottom of our hearts for celebrating {evt.name} with us! "
        f"Your presence, warm wishes, and blessings made our winter wedding truly unforgettable.\n\n"
        f"With love and gratitude,\n"
        f"{evt.bride_name} & {evt.groom_name}"
    )


def _serialize_thank_you(db: Session, msg: ThankYouMessage) -> Dict[str, Any]:
    try:
        selected_ids = json.loads(msg.selected_guest_ids_json or "[]")
    except json.JSONDecodeError:
        selected_ids = []

    deliveries = (
        db.query(ThankYouDelivery, Guest.full_name, Guest.mobile_number)
        .join(Guest, Guest.id == ThankYouDelivery.guest_id)
        .filter(ThankYouDelivery.thank_you_id == msg.id)
        .order_by(ThankYouDelivery.created_at.asc())
        .all()
    )
    stats = {"total": len(deliveries), "delivered": 0, "queued": 0, "read": 0, "scheduled": 0}
    delivery_rows = []
    for d, g_name, g_mobile in deliveries:
        key = d.status.lower()
        if key in stats:
            stats[key] += 1
        delivery_rows.append(
            {
                "delivery_id": d.id,
                "guest_id": d.guest_id,
                "guest_name": g_name,
                "mobile_number": g_mobile,
                "status": d.status,
                "delivered_at": d.delivered_at.isoformat() if d.delivered_at else None,
                "read_at": d.read_at.isoformat() if d.read_at else None,
            }
        )

    return {
        "id": msg.id,
        "event_id": msg.event_id,
        "title": msg.title,
        "message_text": msg.message_text,
        "bride_name": msg.bride_name,
        "groom_name": msg.groom_name,
        "photo_url": msg.photo_url,
        "target_mode": msg.target_mode,
        "selected_guest_ids": selected_ids,
        "scheduled_for": msg.scheduled_for,
        "status": msg.status,
        "organizer_approved": bool(msg.organizer_approved),
        "approved_at": msg.approved_at.isoformat() if msg.approved_at else None,
        "sent_at": msg.sent_at.isoformat() if msg.sent_at else None,
        "is_demo": bool(msg.is_demo),
        "created_at": msg.created_at.isoformat(),
        "delivery_stats": stats,
        "deliveries": delivery_rows,
    }


def _serialize_recommendation(rec: WinterPlaceRecommendation) -> Dict[str, Any]:
    return {
        "id": rec.id,
        "event_id": rec.event_id,
        "place_name": rec.place_name,
        "category": rec.category,
        "winter_experience_tag": rec.winter_experience_tag,
        "photo_url": rec.photo_url,
        "description": rec.description,
        "full_address": rec.full_address,
        "google_maps_url": rec.google_maps_url,
        "distance_from_venue": rec.distance_from_venue,
        "estimated_travel_time": rec.estimated_travel_time,
        "suggested_visiting_time": rec.suggested_visiting_time,
        "opening_hours": rec.opening_hours,
        "transport_info": rec.transport_info,
        "organizer_notes": rec.organizer_notes,
        "organizer_approved": bool(rec.organizer_approved),
        "is_demo": bool(rec.is_demo),
        "created_at": rec.created_at.isoformat(),
    }


@router.get("/api/events/{event_id}/thank-you-winter")
def get_thank_you_and_winter_hub(
    event_id: str,
    org: Organizer = Depends(get_current_organizer),
    db: Session = Depends(get_db),
):
    evt = _require_event(db, event_id, org.id)
    messages = (
        db.query(ThankYouMessage)
        .filter(ThankYouMessage.event_id == evt.id)
        .order_by(ThankYouMessage.created_at.desc())
        .all()
    )
    recs = (
        db.query(WinterPlaceRecommendation)
        .filter(WinterPlaceRecommendation.event_id == evt.id)
        .order_by(WinterPlaceRecommendation.created_at.asc())
        .all()
    )
    return {
        "event_id": evt.id,
        "sample_template": _sample_thank_you_template(evt),
        "categories": WINTER_CATEGORIES,
        "winter_experience_tags": WINTER_EXPERIENCE_TAGS,
        "thank_you_messages": [_serialize_thank_you(db, m) for m in messages],
        "recommendations": [_serialize_recommendation(r) for r in recs],
    }


@router.post("/api/events/{event_id}/thank-you", status_code=status.HTTP_201_CREATED)
def create_thank_you_message(
    event_id: str,
    payload: ThankYouCreateRequest,
    org: Organizer = Depends(get_current_organizer),
    db: Session = Depends(get_db),
):
    evt = _require_event(db, event_id, org.id)
    now = datetime.now(timezone.utc)
    msg = ThankYouMessage(
        id=f"TYM{uuid.uuid4().hex[:10].upper()}",
        event_id=evt.id,
        title=payload.title.strip(),
        message_text=payload.message_text.strip(),
        bride_name=(payload.bride_name or evt.bride_name).strip(),
        groom_name=(payload.groom_name or evt.groom_name).strip(),
        photo_url=payload.photo_url.strip() if payload.photo_url else None,
        target_mode=payload.target_mode,
        selected_guest_ids_json=json.dumps(payload.selected_guest_ids),
        scheduled_for=payload.scheduled_for.strip() if payload.scheduled_for else None,
        status="SCHEDULED" if payload.scheduled_for else "DRAFT",
        organizer_approved=payload.organizer_approved,
        approved_at=now if payload.organizer_approved else None,
        is_demo=False,
    )
    db.add(msg)
    write_audit_log(
        db, "ORGANIZER", org.id, "CREATE_THANK_YOU",
        f"Created thank-you message {msg.id} for {evt.id}", event_id=evt.id,
    )
    db.commit()
    db.refresh(msg)
    return _serialize_thank_you(db, msg)


@router.put("/api/events/{event_id}/thank-you/{message_id}")
def update_thank_you_message(
    event_id: str,
    message_id: str,
    payload: ThankYouUpdateRequest,
    org: Organizer = Depends(get_current_organizer),
    db: Session = Depends(get_db),
):
    evt = _require_event(db, event_id, org.id)
    msg = (
        db.query(ThankYouMessage)
        .filter(ThankYouMessage.id == message_id, ThankYouMessage.event_id == evt.id)
        .first()
    )
    if not msg:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Thank-you message not found")

    updates = payload.model_dump(exclude_unset=True)
    if "selected_guest_ids" in updates:
        msg.selected_guest_ids_json = json.dumps(updates.pop("selected_guest_ids") or [])
    if "organizer_approved" in updates:
        msg.organizer_approved = bool(updates.pop("organizer_approved"))
        msg.approved_at = datetime.now(timezone.utc) if msg.organizer_approved else None
    for k, v in updates.items():
        if isinstance(v, str):
            v = v.strip()
        setattr(msg, k, v)

    write_audit_log(
        db, "ORGANIZER", org.id, "UPDATE_THANK_YOU",
        f"Updated thank-you message {msg.id}", event_id=evt.id,
    )
    db.commit()
    db.refresh(msg)
    return _serialize_thank_you(db, msg)


@router.post("/api/events/{event_id}/thank-you/{message_id}/send")
async def send_thank_you_message(
    event_id: str,
    message_id: str,
    payload: ThankYouSendRequest,
    org: Organizer = Depends(get_current_organizer),
    db: Session = Depends(get_db),
):
    evt = _require_event(db, event_id, org.id)
    msg = (
        db.query(ThankYouMessage)
        .filter(ThankYouMessage.id == message_id, ThankYouMessage.event_id == evt.id)
        .first()
    )
    if not msg:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Thank-you message not found")

    now = datetime.now(timezone.utc)
    msg.organizer_approved = True
    msg.approved_at = now
    if payload.scheduled_for:
        msg.scheduled_for = payload.scheduled_for.strip()

    # Determine target guests
    q = db.query(Guest).filter(
        Guest.event_id == evt.id,
        Guest.status.in_(["CONFIRMED", "CHECKED_IN"]),
    )
    if msg.target_mode == "SELECTED":
        try:
            selected_ids = json.loads(msg.selected_guest_ids_json or "[]")
        except json.JSONDecodeError:
            selected_ids = []
        if not selected_ids:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Please select at least one guest for targeted thank-you delivery.",
            )
        q = q.filter(Guest.id.in_(selected_ids))
    recipients = q.all()

    # Clear previous un-sent/scheduled deliveries for this message so re-sends stay clean
    db.query(ThankYouDelivery).filter(ThankYouDelivery.thank_you_id == msg.id).delete()

    is_scheduled = bool(msg.scheduled_for) and not payload.send_now
    if is_scheduled:
        msg.status = "SCHEDULED"
        for g in recipients:
            rendered = render_thank_you_text(
                msg.message_text, g.full_name, msg.bride_name, msg.groom_name, evt.name
            )
            db.add(
                ThankYouDelivery(
                    id=f"TYD{uuid.uuid4().hex[:10].upper()}",
                    thank_you_id=msg.id,
                    event_id=evt.id,
                    guest_id=g.id,
                    rendered_message=rendered,
                    status="SCHEDULED",
                )
            )
    else:
        msg.status = "SENT"
        msg.sent_at = now
        for g in recipients:
            rendered = render_thank_you_text(
                msg.message_text, g.full_name, msg.bride_name, msg.groom_name, evt.name
            )
            delivery_id = f"TYD{uuid.uuid4().hex[:10].upper()}"
            ws_sent = await ws_manager.send_to_guest(
                evt.id,
                g.id,
                {
                    "type": "THANK_YOU_RECEIVED",
                    "delivery_id": delivery_id,
                    "thank_you_id": msg.id,
                    "title": msg.title,
                    "message": rendered,
                    "bride_name": msg.bride_name,
                    "groom_name": msg.groom_name,
                    "photo_url": msg.photo_url,
                    "created_at": now.isoformat(),
                },
            )
            db.add(
                ThankYouDelivery(
                    id=delivery_id,
                    thank_you_id=msg.id,
                    event_id=evt.id,
                    guest_id=g.id,
                    rendered_message=rendered,
                    status="DELIVERED" if ws_sent else "QUEUED",
                    delivered_at=now if ws_sent else None,
                )
            )

    write_audit_log(
        db, "ORGANIZER", org.id, "SEND_THANK_YOU",
        f"{'Scheduled' if is_scheduled else 'Sent'} thank-you {msg.id} to {len(recipients)} guest(s)",
        event_id=evt.id,
    )
    db.commit()
    db.refresh(msg)
    return _serialize_thank_you(db, msg)


@router.post("/api/events/{event_id}/thank-you-winter/upload-photo")
async def upload_thank_you_or_place_photo(
    event_id: str,
    file: UploadFile = File(...),
    org: Organizer = Depends(get_current_organizer),
    db: Session = Depends(get_db),
):
    _require_event(db, event_id, org.id)
    ext = Path(file.filename or "photo.jpg").suffix.lower() or ".jpg"
    if ext not in ALLOWED_PHOTO_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unsupported image format. Please upload JPG, PNG, WEBP, or GIF.",
        )
    content = await file.read()
    if len(content) > 8 * 1024 * 1024:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Image size must be 8 MB or less.",
        )
    key = f"photo_{uuid.uuid4().hex[:12]}{ext}"
    storage = S3StorageService()
    storage.save_bytes(key, content)
    return {"photo_url": f"/api/thank-you-winter/photos/{key}", "filename": key}


@router.get("/api/thank-you-winter/photos/{filename}")
def get_uploaded_photo(filename: str):
    if "/" in filename or "\\" in filename or ".." in filename:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid filename")
    storage = S3StorageService()
    path = storage.get_local_path(filename)
    if not path.exists():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Photo not found")
    return FileResponse(path)


@router.post("/api/events/{event_id}/winter-recommendations", status_code=status.HTTP_201_CREATED)
def create_winter_recommendation(
    event_id: str,
    payload: WinterRecommendationCreateRequest,
    org: Organizer = Depends(get_current_organizer),
    db: Session = Depends(get_db),
):
    evt = _require_event(db, event_id, org.id)
    rec = WinterPlaceRecommendation(
        id=f"WPR{uuid.uuid4().hex[:10].upper()}",
        event_id=evt.id,
        place_name=payload.place_name.strip(),
        category=payload.category.strip(),
        winter_experience_tag=payload.winter_experience_tag.strip(),
        photo_url=payload.photo_url.strip() if payload.photo_url else None,
        description=payload.description.strip(),
        full_address=payload.full_address.strip(),
        google_maps_url=payload.google_maps_url.strip(),
        distance_from_venue=payload.distance_from_venue.strip(),
        estimated_travel_time=payload.estimated_travel_time.strip(),
        suggested_visiting_time=payload.suggested_visiting_time.strip(),
        opening_hours=payload.opening_hours.strip(),
        transport_info=payload.transport_info.strip(),
        organizer_notes=payload.organizer_notes.strip(),
        organizer_approved=payload.organizer_approved,
        is_demo=False,
    )
    db.add(rec)
    write_audit_log(
        db, "ORGANIZER", org.id, "CREATE_WINTER_REC",
        f"Added winter recommendation {rec.place_name} ({rec.id})", event_id=evt.id,
    )
    db.commit()
    db.refresh(rec)
    return _serialize_recommendation(rec)


@router.put("/api/events/{event_id}/winter-recommendations/{rec_id}")
def update_winter_recommendation(
    event_id: str,
    rec_id: str,
    payload: WinterRecommendationUpdateRequest,
    org: Organizer = Depends(get_current_organizer),
    db: Session = Depends(get_db),
):
    evt = _require_event(db, event_id, org.id)
    rec = (
        db.query(WinterPlaceRecommendation)
        .filter(WinterPlaceRecommendation.id == rec_id, WinterPlaceRecommendation.event_id == evt.id)
        .first()
    )
    if not rec:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Recommendation not found")

    updates = payload.model_dump(exclude_unset=True)
    for k, v in updates.items():
        if isinstance(v, str):
            v = v.strip()
        setattr(rec, k, v)

    write_audit_log(
        db, "ORGANIZER", org.id, "UPDATE_WINTER_REC",
        f"Updated winter recommendation {rec.id}", event_id=evt.id,
    )
    db.commit()
    db.refresh(rec)
    return _serialize_recommendation(rec)


@router.delete("/api/events/{event_id}/winter-recommendations/{rec_id}")
def delete_winter_recommendation(
    event_id: str,
    rec_id: str,
    org: Organizer = Depends(get_current_organizer),
    db: Session = Depends(get_db),
):
    evt = _require_event(db, event_id, org.id)
    rec = (
        db.query(WinterPlaceRecommendation)
        .filter(WinterPlaceRecommendation.id == rec_id, WinterPlaceRecommendation.event_id == evt.id)
        .first()
    )
    if not rec:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Recommendation not found")
    db.delete(rec)
    write_audit_log(
        db, "ORGANIZER", org.id, "DELETE_WINTER_REC",
        f"Deleted winter recommendation {rec_id}", event_id=evt.id,
    )
    db.commit()
    return {"deleted": True, "id": rec_id}


@router.get("/api/guest/thank-you-winter")
def guest_thank_you_and_winter(
    guest: Guest = Depends(get_current_guest),
    db: Session = Depends(get_db),
):
    now = datetime.now(timezone.utc)
    deliveries = (
        db.query(ThankYouDelivery, ThankYouMessage)
        .join(ThankYouMessage, ThankYouMessage.id == ThankYouDelivery.thank_you_id)
        .filter(
            ThankYouDelivery.guest_id == guest.id,
            ThankYouDelivery.event_id == guest.event_id,
            ThankYouMessage.organizer_approved == True,  # noqa: E712
            ThankYouMessage.status == "SENT",
        )
        .order_by(ThankYouMessage.sent_at.desc(), ThankYouDelivery.created_at.desc())
        .all()
    )

    changed = False
    thank_you_items = []
    for d, m in deliveries:
        if d.status == "QUEUED":
            d.status = "DELIVERED"
            d.delivered_at = now
            changed = True
        thank_you_items.append(
            {
                "delivery_id": d.id,
                "thank_you_id": m.id,
                "title": m.title,
                "message": d.rendered_message,
                "bride_name": m.bride_name,
                "groom_name": m.groom_name,
                "photo_url": m.photo_url,
                "status": d.status,
                "sent_at": m.sent_at.isoformat() if m.sent_at else d.created_at.isoformat(),
                "read_at": d.read_at.isoformat() if d.read_at else None,
            }
        )
    if changed:
        db.commit()

    recs = (
        db.query(WinterPlaceRecommendation)
        .filter(
            WinterPlaceRecommendation.event_id == guest.event_id,
            WinterPlaceRecommendation.organizer_approved == True,  # noqa: E712
        )
        .order_by(WinterPlaceRecommendation.created_at.asc())
        .all()
    )

    return {
        "event_id": guest.event_id,
        "thank_you_messages": thank_you_items,
        "recommendations": [_serialize_recommendation(r) for r in recs],
        "winter_experience_tags": WINTER_EXPERIENCE_TAGS,
    }


@router.post("/api/guest/thank-you/{delivery_id}/read")
def guest_mark_thank_you_read(
    delivery_id: str,
    guest: Guest = Depends(get_current_guest),
    db: Session = Depends(get_db),
):
    delivery = (
        db.query(ThankYouDelivery)
        .filter(
            ThankYouDelivery.id == delivery_id,
            ThankYouDelivery.guest_id == guest.id,
            ThankYouDelivery.event_id == guest.event_id,
        )
        .first()
    )
    if not delivery:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Thank-you delivery not found")
    delivery.status = "READ"
    delivery.read_at = datetime.now(timezone.utc)
    if not delivery.delivered_at:
        delivery.delivered_at = delivery.read_at
    db.commit()
    return {"delivery_id": delivery.id, "status": delivery.status}
