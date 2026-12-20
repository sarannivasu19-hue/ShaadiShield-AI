# ShaadiShield AI — Database Schema

Supports SQLite (`shaadishield.db`) locally and PostgreSQL in production via SQLAlchemy 2. Safe additive migrations run on startup without dropping existing tables or records.

## Core Tables (`backend/app/models/entities.py`)
- `organizers` — Organizer & Platform Admin accounts (`id`, `email`, `password_hash`, `role`, `is_active`, `email_verified`, `reset_token`)
- `events` — Wedding events (`id`, `organizer_id` FK, `bride_name`, `groom_name`, `qr_token`, `total_capacity`, `weather_status`, `weather_temp_c`)
- `invitations` — Pre-registration invite list (`id`, `event_id` FK, `status`)
- `guests` — Registered guest groups (`id`, `event_id` FK, `mobile_number`, `attendee_count`, `status`, unique `(event_id, mobile_number)`)
- `guest_members` — Individual attendees in a guest group
- `tables` & `seats` — Venue tables and individual seats (`AVAILABLE` | `RESERVED` | `OCCUPIED`)
- `seat_assignments` — Unique seat-to-member mapping (`seat_id` unique constraint prevents double allocation)
- `announcements`, `notifications`, `voice_messages`, `transcriptions`, `translations`
- `attendance`, `audit_logs`, `conversations`, `private_messages`, `welcome_messages`

## Beyond the Celebration Tables (`backend/app/models/thank_you_winter.py`)
- `thank_you_messages` — Thank-you keepsakes (`id`, `event_id` FK, `bride_name`, `groom_name`, `photo_url`, `target_mode`, `scheduled_for`, `status`, `organizer_approved`)
- `thank_you_deliveries` — Per-guest delivery & read tracking (`SCHEDULED` | `QUEUED` | `DELIVERED` | `READ`)
- `winter_place_recommendations` — Curated winter places (`id`, `event_id` FK, `place_name`, `category`, `winter_experience_tag`, `google_maps_url`, `organizer_approved`)
