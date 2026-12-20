# ShaadiShield AI — Architecture

## 1. System Overview
```
React + TypeScript + Vite (Port 5174)
        │  REST (/api/*) & WebSocket (/ws/events/{event_id})
        ▼
FastAPI Backend (Port 8001)
  ├── Auth & RBAC Middleware (PBKDF2 + JWT: ORGANIZER / GUEST)
  ├── Event & QR Manager (events.py)
  ├── Atomic Seat Allocator (seat_allocator.py, mutex / SELECT FOR UPDATE)
  ├── Communication, Voice & Weather (communications.py)
  ├── Beyond the Celebration (thank_you_winter.py)
  ├── Attendance & Audit Logs (attendance.py)
  └── Service Adapters (adapters.py)
        ├── Local SQLite / PostgreSQL (SQLAlchemy 2)
        ├── Local Media Storage (uploads/) / Optional S3
        ├── Open-Meteo Free Weather API
        └── AWS SAM WinterAdvisoryFunction (aws-sam/winter_advisory/app.py)
```

## 2. Database Integrity & Schema
- `organizers`, `events`, `invitations`, `guests`, `guest_members`
- `tables`, `seats`, `seat_assignments` (unique seat constraint prevents double allocation)
- `announcements`, `notifications`, `voice_messages`, `transcriptions`, `translations`
- `attendance`, `audit_logs`, `conversations`, `private_messages`, `welcome_messages`
- `thank_you_messages`, `thank_you_deliveries`, `winter_place_recommendations`

## 3. Security & Event Isolation
- Passwords hashed with PBKDF2-HMAC-SHA256.
- Organizers can only access events where `event.organizer_id == current_organizer.id`.
- Guests receive event-scoped JWTs (`role="GUEST"`, `event_id`) and can only access their own data within that event.
- File uploads validate extensions and size limits before writing to `uploads/`.
- Weather alerts and thank-you messages require explicit Organizer approval before guest visibility.
