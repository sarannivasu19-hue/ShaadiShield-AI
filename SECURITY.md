# ShaadiShield AI — Security & Access Control

- **Password Hashing**: PBKDF2-HMAC-SHA256 with 120,000 iterations and per-user random 16-byte salts (`backend/app/middleware/security.py`).
- **Session & Token Security**: Signed HS256 JWT access & refresh tokens with expiration checks and `/api/auth/logout` token revocation.
- **Role-Based Access Control (RBAC)**:
  - `ADMIN`: Platform administration (`/api/admin/*`) — blocked (`403`) for Organizers and Guests.
  - `ORGANIZER`: Event management, seating, communications, weather, and Beyond the Celebration — scoped strictly to `event.organizer_id == current_organizer.id`.
  - `GUEST`: Event-scoped JWT (`event_id` claim) — can only access their own seats, messages, thank-you cards, and approved recommendations.
- **Concurrency & Data Integrity**: Duplicate guest mobile registration prevented per event; seat allocation uses mutex/row-level locking and unique seat constraints.
- **Upload & Logging Hygiene**: Photo and audio uploads validate file extensions and size limits; `CloudWatchLogger` strips sensitive keys (`password`, `token`, `secret`).
- **Secrets**: `.env.example` and `.env.production.example` contain zero real secrets; AWS keys are never exposed to `frontend/`.
