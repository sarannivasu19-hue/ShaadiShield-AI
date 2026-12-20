# ShaadiShield AI — Production Checklist

- [x] `APP_MODE=production` rejects default `APP_SECRET_KEY` (`backend/app/config.py`).
- [x] PBKDF2-HMAC-SHA256 password hashing & DB-persisted JWT revocation (`revoked_tokens`).
- [x] Role-based access control (`ADMIN`, `ORGANIZER`, `GUEST`) & event-level ownership checks.
- [x] Rate limiting on auth & public registration endpoints.
- [x] File upload extension and size validation on voice & photo uploads.
- [x] Frontend `getApiUrl()` and `getWsUrl()` support `VITE_API_BASE_URL` with zero hardcoded `localhost` in production bundles.
- [x] `render.yaml` includes SPA rewrite rule (`/* -> /index.html`) for React Router refresh support.
- [x] `backend/Dockerfile`, `frontend/Dockerfile`, `docker-compose.yml`, and `.env.production.example` prepared.
- [ ] Provision production PostgreSQL database & persistent upload storage (or S3) on target host before going live.
- [ ] Set `CORS_ORIGINS`, `PUBLIC_FRONTEND_URL`, and `VITE_API_BASE_URL` to production domains.
