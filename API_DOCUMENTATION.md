# ShaadiShield AI — API Documentation

Interactive Swagger/OpenAPI documentation is available locally at `http://127.0.0.1:8001/docs`.

## Authentication (`/api/auth`)
- `POST /api/auth/register` — Register Organizer account
- `POST /api/auth/login` — Login (Organizer or Platform Admin) -> JWT access + refresh tokens
- `POST /api/auth/refresh` — Refresh access token
- `POST /api/auth/logout` — Revoke current session token
- `POST /api/auth/verify-email` — Verify email token
- `POST /api/auth/forgot-password` & `POST /api/auth/reset-password` — Password reset flow
- `GET /api/auth/me` — Current user profile & provider status

## Platform Administration (`/api/admin`, `ADMIN` role only)
- `GET /api/admin/overview` — Platform stats, users, events, guests, audit logs, AWS adapter status
- `PATCH /api/admin/organizers/{org_id}/status` — Activate/deactivate organizer account

## Events, QR & Seating (`/api/events`)
- `GET /api/events`, `POST /api/events`, `GET /api/events/{id}`, `PUT /api/events/{id}`, `DELETE /api/events/{id}`
- `GET /api/events/{id}/summary`, `GET /api/events/{id}/qr`
- `GET /api/events/{id}/seating`, `POST /api/events/{id}/seating/reassign`

## Public & Guest (`/api/public`, `/api/guest`)
- `GET /api/public/events/{id}?token=...` — Public event info for QR scan
- `POST /api/public/events/{id}/register?token=...` — Guest QR registration + atomic seat allocation
- `GET /api/guest/dashboard`, `GET /api/guest/announcements`, `POST /api/guest/notifications/{id}/read`
- `GET /api/guest/chat`, `POST /api/guest/chat`

## Communication, Voice & Weather (`/api/events/{id}`)
- `GET/POST /api/events/{id}/announcements` (supports `target_mode`: `ALL` | `SELECTED`, `scheduled_for`)
- `POST /api/events/{id}/voice-announcements`, `PUT /api/events/{id}/voice/{voice_id}/transcript`, `GET /api/media/voice/{filename}`
- `POST /api/events/{id}/weather`, `POST /api/events/{id}/weather/live` (invokes `WinterAdvisoryFunction`)

## Beyond the Celebration (`/api/events/{id}`, `/api/guest`)
- `GET /api/events/{id}/thank-you-winter`
- `POST/PUT /api/events/{id}/thank-you`, `POST /api/events/{id}/thank-you/{msg_id}/send`
- `POST /api/events/{id}/thank-you-winter/upload-photo`, `GET /api/thank-you-winter/photos/{filename}`
- `POST/PUT/DELETE /api/events/{id}/winter-recommendations`
- `GET /api/guest/thank-you-winter`, `POST /api/guest/thank-you/{delivery_id}/read`
