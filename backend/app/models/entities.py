"""SQLAlchemy relational models for all 15 ShaadiShield AI tables."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import (
    Boolean,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
    Index,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.session import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Organizer(Base):
    __tablename__ = "organizers"

    id: Mapped[str] = mapped_column(String(32), primary_key=True)  # e.g. ORG1001
    username: Mapped[Optional[str]] = mapped_column(String(80), unique=True, index=True, nullable=True)
    full_name: Mapped[str] = mapped_column(String(120), nullable=False)
    email: Mapped[str] = mapped_column(String(160), unique=True, index=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(256), nullable=False)
    organization_name: Mapped[str] = mapped_column(String(160), default="ShaadiShield Events")
    phone: Mapped[Optional[str]] = mapped_column(String(32), nullable=True)
    role: Mapped[str] = mapped_column(String(24), default="ORGANIZER")  # ORGANIZER | ADMIN
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    must_change_password: Mapped[bool] = mapped_column(Boolean, default=False)
    token_version: Mapped[int] = mapped_column(Integer, default=0)
    email_verified: Mapped[bool] = mapped_column(Boolean, default=False)
    verification_token: Mapped[Optional[str]] = mapped_column(String(128), nullable=True)
    reset_token: Mapped[Optional[str]] = mapped_column(String(128), nullable=True)
    reset_token_expires_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    is_demo: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    events: Mapped[list["Event"]] = relationship(back_populates="organizer", cascade="all, delete-orphan")


class Event(Base):
    __tablename__ = "events"

    id: Mapped[str] = mapped_column(String(32), primary_key=True)  # e.g. EVT1001
    organizer_id: Mapped[str] = mapped_column(ForeignKey("organizers.id", ondelete="CASCADE"), index=True)
    name: Mapped[str] = mapped_column(String(180), nullable=False)
    bride_name: Mapped[str] = mapped_column(String(100), nullable=False)
    groom_name: Mapped[str] = mapped_column(String(100), nullable=False)
    bride_father_name: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    bride_mother_name: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    groom_father_name: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    groom_mother_name: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    primary_wedding_person: Mapped[str] = mapped_column(String(24), default="BRIDE")  # BRIDE | GROOM
    auto_welcome_enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    common_welcome_message: Mapped[str] = mapped_column(
        Text,
        default="Welcome to our wedding celebration! We are happy to have you with us. Please check your assigned table and enjoy the celebration.",
    )
    event_date: Mapped[str] = mapped_column(String(32), nullable=False)
    end_date: Mapped[Optional[str]] = mapped_column(String(32), nullable=True)
    duration_days: Mapped[int] = mapped_column(Integer, default=1)
    expected_guests: Mapped[int] = mapped_column(Integer, default=100)
    expected_children: Mapped[int] = mapped_column(Integer, default=0)
    guests_requiring_accommodation: Mapped[int] = mapped_column(Integer, default=0)
    guests_requiring_transport: Mapped[int] = mapped_column(Integer, default=0)
    winter_mode_enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    location_details: Mapped[str] = mapped_column(Text, default="")
    event_time: Mapped[str] = mapped_column(String(32), nullable=False)
    venue_name: Mapped[str] = mapped_column(String(180), nullable=False)
    venue_address: Mapped[str] = mapped_column(String(300), nullable=False)
    total_capacity: Mapped[int] = mapped_column(Integer, nullable=False)
    num_tables: Mapped[int] = mapped_column(Integer, nullable=False)
    seats_per_table: Mapped[int] = mapped_column(Integer, nullable=False)
    description: Mapped[str] = mapped_column(Text, default="")
    schedule_json: Mapped[str] = mapped_column(Text, default="[]")
    qr_token: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    weather_status: Mapped[str] = mapped_column(String(80), default="Clear")
    weather_temp_c: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    weather_updated_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    weather_source: Mapped[str] = mapped_column(String(40), default="manual_entry")
    is_demo: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)

    organizer: Mapped["Organizer"] = relationship(back_populates="events")
    tables: Mapped[list["SeatingTable"]] = relationship(back_populates="event", cascade="all, delete-orphan")
    guests: Mapped[list["Guest"]] = relationship(back_populates="event", cascade="all, delete-orphan")
    invitations: Mapped[list["Invitation"]] = relationship(back_populates="event", cascade="all, delete-orphan")
    announcements: Mapped[list["Announcement"]] = relationship(back_populates="event", cascade="all, delete-orphan")


class Invitation(Base):
    __tablename__ = "invitations"

    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    event_id: Mapped[str] = mapped_column(ForeignKey("events.id", ondelete="CASCADE"), index=True)
    invitee_name: Mapped[str] = mapped_column(String(120), nullable=False)
    mobile_number: Mapped[Optional[str]] = mapped_column(String(24), nullable=True)
    status: Mapped[str] = mapped_column(String(20), default="INVITED")  # INVITED | CONFIRMED | CHECKED_IN
    expected_attendees: Mapped[int] = mapped_column(Integer, default=1)
    is_demo: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    event: Mapped["Event"] = relationship(back_populates="invitations")


class Guest(Base):
    __tablename__ = "guests"
    __table_args__ = (
        UniqueConstraint("event_id", "mobile_number", name="uq_guest_event_mobile"),
    )

    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    event_id: Mapped[str] = mapped_column(ForeignKey("events.id", ondelete="CASCADE"), index=True)
    full_name: Mapped[str] = mapped_column(String(120), nullable=False)
    mobile_number: Mapped[str] = mapped_column(String(24), nullable=False, index=True)
    attendee_count: Mapped[int] = mapped_column(Integer, nullable=False)
    family_details: Mapped[str] = mapped_column(Text, default="")
    preferred_language: Mapped[str] = mapped_column(String(16), default="en")  # en | ta | hi
    requires_accommodation: Mapped[bool] = mapped_column(Boolean, default=False)
    requires_transport: Mapped[bool] = mapped_column(Boolean, default=False)
    children_count: Mapped[int] = mapped_column(Integer, default=0)
    attending_days_json: Mapped[str] = mapped_column(Text, default="[1]")
    status: Mapped[str] = mapped_column(String(20), default="CONFIRMED")  # INVITED | CONFIRMED | CHECKED_IN | CANCELLED
    access_token_hash: Mapped[str] = mapped_column(String(128), unique=True, index=True, nullable=False)
    first_login_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    personalized_welcome_sent: Mapped[bool] = mapped_column(Boolean, default=False)
    common_welcome_sent: Mapped[bool] = mapped_column(Boolean, default=False)
    is_demo: Mapped[bool] = mapped_column(Boolean, default=False)
    registered_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)

    event: Mapped["Event"] = relationship(back_populates="guests")
    members: Mapped[list["GuestMember"]] = relationship(back_populates="guest", cascade="all, delete-orphan")
    seat_assignments: Mapped[list["SeatAssignment"]] = relationship(back_populates="guest")


class GuestMember(Base):
    __tablename__ = "guest_members"

    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    guest_id: Mapped[str] = mapped_column(ForeignKey("guests.id", ondelete="CASCADE"), index=True)
    event_id: Mapped[str] = mapped_column(ForeignKey("events.id", ondelete="CASCADE"), index=True)
    member_name: Mapped[str] = mapped_column(String(120), nullable=False)
    is_primary: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    guest: Mapped["Guest"] = relationship(back_populates="members")


class SeatingTable(Base):
    __tablename__ = "tables"
    __table_args__ = (
        UniqueConstraint("event_id", "table_number", name="uq_event_table_number"),
    )

    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    event_id: Mapped[str] = mapped_column(ForeignKey("events.id", ondelete="CASCADE"), index=True)
    table_number: Mapped[int] = mapped_column(Integer, nullable=False)
    table_label: Mapped[str] = mapped_column(String(32), nullable=False)  # e.g. Table 08
    capacity: Mapped[int] = mapped_column(Integer, nullable=False)

    event: Mapped["Event"] = relationship(back_populates="tables")
    seats: Mapped[list["Seat"]] = relationship(back_populates="table", cascade="all, delete-orphan")


class Seat(Base):
    __tablename__ = "seats"
    __table_args__ = (
        UniqueConstraint("table_id", "seat_number", name="uq_table_seat_number"),
        Index("ix_seats_event_status", "event_id", "status"),
    )

    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    event_id: Mapped[str] = mapped_column(ForeignKey("events.id", ondelete="CASCADE"), index=True)
    table_id: Mapped[str] = mapped_column(ForeignKey("tables.id", ondelete="CASCADE"), index=True)
    seat_number: Mapped[int] = mapped_column(Integer, nullable=False)
    seat_label: Mapped[str] = mapped_column(String(32), nullable=False)  # e.g. T08-S01
    status: Mapped[str] = mapped_column(String(20), default="AVAILABLE")  # AVAILABLE | RESERVED | OCCUPIED

    table: Mapped["SeatingTable"] = relationship(back_populates="seats")


class SeatAssignment(Base):
    __tablename__ = "seat_assignments"
    __table_args__ = (
        Index("ix_seat_assignments_event_active", "event_id", "is_active"),
    )

    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    event_id: Mapped[str] = mapped_column(ForeignKey("events.id", ondelete="CASCADE"), index=True)
    guest_id: Mapped[str] = mapped_column(ForeignKey("guests.id", ondelete="CASCADE"), index=True)
    guest_member_id: Mapped[str] = mapped_column(ForeignKey("guest_members.id", ondelete="CASCADE"), index=True)
    table_id: Mapped[str] = mapped_column(ForeignKey("tables.id", ondelete="CASCADE"), index=True)
    seat_id: Mapped[str] = mapped_column(ForeignKey("seats.id", ondelete="CASCADE"), index=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    assigned_by: Mapped[str] = mapped_column(String(40), default="AUTO_ALGORITHM")
    assigned_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    released_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    guest: Mapped["Guest"] = relationship(back_populates="seat_assignments")


class Announcement(Base):
    __tablename__ = "announcements"

    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    event_id: Mapped[str] = mapped_column(ForeignKey("events.id", ondelete="CASCADE"), index=True)
    organizer_id: Mapped[str] = mapped_column(ForeignKey("organizers.id", ondelete="CASCADE"))
    title: Mapped[str] = mapped_column(String(160), default="Event Update")
    message_template: Mapped[str] = mapped_column(Text, nullable=False)
    category: Mapped[str] = mapped_column(String(32), default="GENERAL")  # GENERAL | WELCOME | VOICE | WEATHER
    is_personalized: Mapped[bool] = mapped_column(Boolean, default=False)
    delivery_status: Mapped[str] = mapped_column(String(24), default="DELIVERED")  # CREATED|QUEUED|DELIVERED|READ|FAILED
    voice_message_id: Mapped[Optional[str]] = mapped_column(ForeignKey("voice_messages.id", ondelete="SET NULL"), nullable=True)
    weather_approved: Mapped[bool] = mapped_column(Boolean, default=True)
    is_demo: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    event: Mapped["Event"] = relationship(back_populates="announcements")


class VoiceMessage(Base):
    __tablename__ = "voice_messages"

    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    event_id: Mapped[str] = mapped_column(ForeignKey("events.id", ondelete="CASCADE"), index=True)
    organizer_id: Mapped[str] = mapped_column(ForeignKey("organizers.id", ondelete="CASCADE"))
    file_path: Mapped[str] = mapped_column(String(300), nullable=False)
    original_filename: Mapped[Optional[str]] = mapped_column(String(260), nullable=True)
    content_type: Mapped[str] = mapped_column(String(64), default="audio/webm")
    duration_seconds: Mapped[int] = mapped_column(Integer, default=0)
    original_language: Mapped[str] = mapped_column(String(16), default="en")
    transcription_status: Mapped[str] = mapped_column(String(32), default="MANUAL_DEMO")
    storage_provider: Mapped[str] = mapped_column(String(24), default="local")
    is_demo: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class Transcription(Base):
    __tablename__ = "transcriptions"

    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    voice_message_id: Mapped[str] = mapped_column(ForeignKey("voice_messages.id", ondelete="CASCADE"), unique=True)
    text: Mapped[str] = mapped_column(Text, default="")
    language: Mapped[str] = mapped_column(String(16), default="en")
    provider: Mapped[str] = mapped_column(String(32), default="demo_manual")  # demo_manual | aws_transcribe
    is_demo_transcript: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class Translation(Base):
    __tablename__ = "translations"
    __table_args__ = (
        UniqueConstraint("announcement_id", "target_language", name="uq_ann_target_lang"),
    )

    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    announcement_id: Mapped[str] = mapped_column(ForeignKey("announcements.id", ondelete="CASCADE"), index=True)
    source_language: Mapped[str] = mapped_column(String(16), default="en")
    target_language: Mapped[str] = mapped_column(String(16), nullable=False)
    translated_text: Mapped[str] = mapped_column(Text, nullable=False)
    provider: Mapped[str] = mapped_column(String(32), default="demo_mock")  # demo_mock | aws_translate
    is_demo_translation: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class Notification(Base):
    __tablename__ = "notifications"
    __table_args__ = (
        UniqueConstraint("announcement_id", "guest_id", name="uq_notification_ann_guest"),
    )

    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    event_id: Mapped[str] = mapped_column(ForeignKey("events.id", ondelete="CASCADE"), index=True)
    announcement_id: Mapped[str] = mapped_column(ForeignKey("announcements.id", ondelete="CASCADE"), index=True)
    guest_id: Mapped[str] = mapped_column(ForeignKey("guests.id", ondelete="CASCADE"), index=True)
    rendered_message: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(20), default="QUEUED")  # CREATED|QUEUED|DELIVERED|READ|FAILED
    delivered_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    read_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class Attendance(Base):
    __tablename__ = "attendance"
    __table_args__ = (
        UniqueConstraint("event_id", "guest_id", name="uq_attendance_event_guest"),
    )

    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    event_id: Mapped[str] = mapped_column(ForeignKey("events.id", ondelete="CASCADE"), index=True)
    guest_id: Mapped[str] = mapped_column(ForeignKey("guests.id", ondelete="CASCADE"), index=True)
    checked_in_count: Mapped[int] = mapped_column(Integer, nullable=False)
    checked_in_by: Mapped[str] = mapped_column(String(32), nullable=False)
    checked_in_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    event_id: Mapped[Optional[str]] = mapped_column(String(32), nullable=True, index=True)
    actor_role: Mapped[str] = mapped_column(String(24), nullable=False)
    actor_id: Mapped[str] = mapped_column(String(64), nullable=False)
    action: Mapped[str] = mapped_column(String(80), nullable=False)
    details: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class GuestWelcomeDelivery(Base):
    __tablename__ = "guest_welcome_deliveries"
    __table_args__ = (
        UniqueConstraint("event_id", "guest_id", "welcome_type", name="uq_welcome_guest_type"),
    )

    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    event_id: Mapped[str] = mapped_column(ForeignKey("events.id", ondelete="CASCADE"), index=True)
    guest_id: Mapped[str] = mapped_column(ForeignKey("guests.id", ondelete="CASCADE"), index=True)
    welcome_type: Mapped[str] = mapped_column(String(24), nullable=False)  # PERSONALIZED | COMMON
    message_text: Mapped[str] = mapped_column(Text, nullable=False)
    is_read: Mapped[bool] = mapped_column(Boolean, default=False)
    delivered_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class PrivateConversation(Base):
    __tablename__ = "private_conversations"
    __table_args__ = (
        UniqueConstraint("event_id", "guest_id", name="uq_private_conv_event_guest"),
    )

    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    event_id: Mapped[str] = mapped_column(ForeignKey("events.id", ondelete="CASCADE"), index=True)
    guest_id: Mapped[str] = mapped_column(ForeignKey("guests.id", ondelete="CASCADE"), index=True)
    organizer_id: Mapped[str] = mapped_column(ForeignKey("organizers.id", ondelete="CASCADE"), index=True)
    last_message_preview: Mapped[str] = mapped_column(String(280), default="")
    last_message_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    organizer_unread_count: Mapped[int] = mapped_column(Integer, default=0)
    guest_unread_count: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class PrivateMessage(Base):
    __tablename__ = "private_messages"
    __table_args__ = (
        Index("ix_private_msg_conv_created", "conversation_id", "created_at"),
    )

    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    conversation_id: Mapped[str] = mapped_column(
        ForeignKey("private_conversations.id", ondelete="CASCADE"), index=True
    )
    event_id: Mapped[str] = mapped_column(ForeignKey("events.id", ondelete="CASCADE"), index=True)
    sender_role: Mapped[str] = mapped_column(String(16), nullable=False)  # GUEST | ORGANIZER
    sender_id: Mapped[str] = mapped_column(String(32), nullable=False)
    message_text: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(16), default="SENT")  # SENT | DELIVERED | READ
    is_read_by_organizer: Mapped[bool] = mapped_column(Boolean, default=False)
    is_read_by_guest: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class RevokedToken(Base):
    __tablename__ = "revoked_tokens"

    token_hash: Mapped[str] = mapped_column(String(128), primary_key=True)
    revoked_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class WeatherAdvisory(Base):
    __tablename__ = "weather_advisories"

    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    event_id: Mapped[str] = mapped_column(ForeignKey("events.id", ondelete="CASCADE"), index=True)
    condition: Mapped[str] = mapped_column(String(80), nullable=False)
    temperature_c: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    source: Mapped[str] = mapped_column(String(40), default="manual_entry")
    resolved_location: Mapped[Optional[str]] = mapped_column(String(180), nullable=True)
    severity: Mapped[str] = mapped_column(String(24), default="LOW")
    uncomfortable_outdoor: Mapped[bool] = mapped_column(Boolean, default=False)
    suggested_announcement: Mapped[str] = mapped_column(Text, default="")
    recommendations_json: Mapped[str] = mapped_column(Text, default="[]")
    organizer_approved: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
