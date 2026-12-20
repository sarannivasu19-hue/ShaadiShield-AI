"""SQLAlchemy models for Thank You & Winter Experience Recommendations."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import Boolean, DateTime, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.database.session import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class ThankYouMessage(Base):
    __tablename__ = "thank_you_messages"

    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    event_id: Mapped[str] = mapped_column(ForeignKey("events.id", ondelete="CASCADE"), index=True)
    title: Mapped[str] = mapped_column(String(180), default="Thank You for Celebrating With Us")
    message_text: Mapped[str] = mapped_column(Text, nullable=False)
    bride_name: Mapped[str] = mapped_column(String(100), nullable=False)
    groom_name: Mapped[str] = mapped_column(String(100), nullable=False)
    photo_url: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    target_mode: Mapped[str] = mapped_column(String(20), default="ALL")  # ALL | SELECTED
    selected_guest_ids_json: Mapped[str] = mapped_column(Text, default="[]")
    scheduled_for: Mapped[Optional[str]] = mapped_column(String(40), nullable=True)
    status: Mapped[str] = mapped_column(String(24), default="DRAFT")  # DRAFT | SCHEDULED | SENT
    organizer_approved: Mapped[bool] = mapped_column(Boolean, default=True)
    approved_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    sent_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    is_demo: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)


class ThankYouDelivery(Base):
    __tablename__ = "thank_you_deliveries"

    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    thank_you_id: Mapped[str] = mapped_column(
        ForeignKey("thank_you_messages.id", ondelete="CASCADE"), index=True
    )
    event_id: Mapped[str] = mapped_column(ForeignKey("events.id", ondelete="CASCADE"), index=True)
    guest_id: Mapped[str] = mapped_column(ForeignKey("guests.id", ondelete="CASCADE"), index=True)
    rendered_message: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(24), default="QUEUED")  # SCHEDULED | QUEUED | DELIVERED | READ
    delivered_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    read_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class WinterPlaceRecommendation(Base):
    __tablename__ = "winter_place_recommendations"

    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    event_id: Mapped[str] = mapped_column(ForeignKey("events.id", ondelete="CASCADE"), index=True)
    place_name: Mapped[str] = mapped_column(String(180), nullable=False)
    category: Mapped[str] = mapped_column(String(100), nullable=False)
    winter_experience_tag: Mapped[str] = mapped_column(String(100), default="Seasonal sightseeing")
    photo_url: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    description: Mapped[str] = mapped_column(Text, default="")
    full_address: Mapped[str] = mapped_column(Text, default="")
    google_maps_url: Mapped[str] = mapped_column(Text, default="")
    distance_from_venue: Mapped[str] = mapped_column(String(80), default="")
    estimated_travel_time: Mapped[str] = mapped_column(String(80), default="")
    suggested_visiting_time: Mapped[str] = mapped_column(String(120), default="")
    opening_hours: Mapped[str] = mapped_column(String(160), default="")
    transport_info: Mapped[str] = mapped_column(Text, default="")
    organizer_notes: Mapped[str] = mapped_column(Text, default="")
    organizer_approved: Mapped[bool] = mapped_column(Boolean, default=True)
    is_demo: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)
