"""Pydantic request/response schemas for ShaadiShield AI."""

from __future__ import annotations

from typing import List, Literal, Optional
from pydantic import BaseModel, Field


class OrganizerLoginRequest(BaseModel):
    email: str = Field(..., min_length=3, max_length=160)
    password: str = Field(..., min_length=4, max_length=128)


class EventScheduleItem(BaseModel):
    time: str = Field(..., max_length=40)
    title: str = Field(..., max_length=120)
    location: str = Field(default="Main Wedding Hall", max_length=120)


class EventCreateRequest(BaseModel):
    name: str = Field(..., min_length=3, max_length=180)
    bride_name: str = Field(..., min_length=2, max_length=100)
    groom_name: str = Field(..., min_length=2, max_length=100)
    bride_father_name: Optional[str] = Field(default=None, max_length=120)
    bride_mother_name: Optional[str] = Field(default=None, max_length=120)
    groom_father_name: Optional[str] = Field(default=None, max_length=120)
    groom_mother_name: Optional[str] = Field(default=None, max_length=120)
    primary_wedding_person: Literal["BRIDE", "GROOM"] = "BRIDE"
    event_date: str = Field(..., min_length=4, max_length=32)
    end_date: Optional[str] = Field(default=None, max_length=32)
    duration_days: int = Field(default=1, ge=1, le=30)
    expected_guests: int = Field(default=100, ge=1, le=10000)
    expected_children: int = Field(default=0, ge=0, le=2000)
    guests_requiring_accommodation: int = Field(default=0, ge=0, le=10000)
    guests_requiring_transport: int = Field(default=0, ge=0, le=10000)
    winter_mode_enabled: bool = True
    location_details: str = Field(default="", max_length=500)
    event_time: str = Field(..., min_length=2, max_length=32)
    venue_name: str = Field(..., min_length=2, max_length=180)
    venue_address: str = Field(..., min_length=3, max_length=300)
    num_tables: int = Field(..., ge=1, le=200)
    seats_per_table: int = Field(..., ge=1, le=50)
    description: str = Field(default="", max_length=1000)
    schedule: Optional[List[EventScheduleItem]] = None


class EventUpdateRequest(BaseModel):
    name: Optional[str] = Field(default=None, min_length=3, max_length=180)
    bride_name: Optional[str] = Field(default=None, min_length=2, max_length=100)
    groom_name: Optional[str] = Field(default=None, min_length=2, max_length=100)
    bride_father_name: Optional[str] = Field(default=None, max_length=120)
    bride_mother_name: Optional[str] = Field(default=None, max_length=120)
    groom_father_name: Optional[str] = Field(default=None, max_length=120)
    groom_mother_name: Optional[str] = Field(default=None, max_length=120)
    primary_wedding_person: Optional[Literal["BRIDE", "GROOM"]] = None
    event_date: Optional[str] = None
    event_time: Optional[str] = None
    venue_name: Optional[str] = None
    venue_address: Optional[str] = None
    description: Optional[str] = None
    schedule: Optional[List[EventScheduleItem]] = None


class CommonWelcomeConfigRequest(BaseModel):
    auto_welcome_enabled: bool = True
    common_welcome_message: str = Field(..., min_length=2, max_length=2000)


class PrivateMessageCreateRequest(BaseModel):
    message_text: str = Field(..., min_length=1, max_length=1500)


class GuestRegisterRequest(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=120)
    mobile_number: str = Field(..., min_length=7, max_length=20)
    attendee_count: int = Field(..., ge=1, le=20)
    family_details: str = Field(default="", max_length=500)
    member_names: Optional[List[str]] = None
    preferred_language: Literal["en", "ta", "hi"] = "en"
    requires_accommodation: bool = False
    requires_transport: bool = False
    children_count: int = Field(default=0, ge=0, le=15)
    attending_days: Optional[List[int]] = None
    confirm_attendance: bool = True


class ReassignSeatRequest(BaseModel):
    assignment_id: str
    target_seat_id: str


class AnnouncementCreateRequest(BaseModel):
    title: str = Field(default="Wedding Update", max_length=160)
    message_template: str = Field(..., min_length=2, max_length=2000)
    category: Literal["GENERAL", "WELCOME", "WEATHER"] = "GENERAL"
    is_personalized: bool = False
    weather_approved: bool = True
    target_mode: Literal["ALL", "SELECTED"] = "ALL"
    selected_guest_ids: Optional[List[str]] = None
    scheduled_for: Optional[str] = Field(default=None, max_length=40)


class AnnouncementPreviewRequest(BaseModel):
    message_template: str = Field(..., min_length=1, max_length=2000)


class TranslationRequest(BaseModel):
    target_language: Literal["en", "ta", "hi"]
    manual_translation: Optional[str] = Field(default=None, max_length=2000)


class TranscriptUpdateRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=4000)


class WeatherUpdateRequest(BaseModel):
    condition: str = Field(..., min_length=2, max_length=80)
    temperature_c: Optional[int] = Field(default=None, ge=-20, le=60)
    source: Literal["manual_entry", "open_meteo_live"] = "manual_entry"


class WeatherLiveFetchRequest(BaseModel):
    city: Optional[str] = Field(default=None, max_length=120)
    latitude: Optional[float] = Field(default=None, ge=-90, le=90)
    longitude: Optional[float] = Field(default=None, ge=-180, le=180)


class InvitationCreateRequest(BaseModel):
    invitee_name: str = Field(..., min_length=2, max_length=120)
    mobile_number: Optional[str] = Field(default=None, max_length=24)
    expected_attendees: int = Field(default=1, ge=1, le=20)


class CheckInRequest(BaseModel):
    checked_in_count: Optional[int] = Field(default=None, ge=1, le=30)
