# Vercel Backend Deployment Guide (FastAPI Python)

> **Plan:** Vercel Hobby (Free). Do not enable paid plans.

## 1. Project Setup in Vercel
1. Import GitHub repo `ShaadiShield-AI` in Vercel.
2. Set **Root Directory** to `backend`.
3. Vercel uses `backend/vercel.json`, `backend/.vercelignore`, `backend/api/index.py`, and `backend/requirements.txt` (includes `psycopg[binary]`).

## 2. Required Vercel Environment Variables
- `APP_MODE` = `production`
- `APP_SECRET_KEY` = `<64-char-random-secret>`
- `DATABASE_URL` = `<Neon PostgreSQL connection string>`
- `CORS_ORIGINS` = `https://<your-amplify-app>.amplifyapp.com`
- `PUBLIC_FRONTEND_URL` = `https://<your-amplify-app>.amplifyapp.com`
- `DEFAULT_ADMIN_USERNAME` = `Admin`
- `DEFAULT_ADMIN_PASSWORD` = `<strong-initial-password>` (change on first login!)

## 3. Compatibility Notes (Verified)
- **REST APIs & Auth**: Fully compatible with Vercel Python Functions (`backend/api/index.py`).
- **WebSockets (`/ws/events/{event_id}`)**: **NOT supported** on Vercel Python Serverless Functions. `frontend/src/services/api.ts` disables direct WebSocket when `VITE_API_BASE_URL` is set without `VITE_WS_BASE_URL`, and `GuestDashboardPage.tsx` / `OrganizerDashboard.tsx` automatically recover announcements, chat replies, and thank-you messages via HTTP polling.
- **File Uploads (`uploads/`)**: On Vercel, `config.py` automatically uses `/tmp/shaadishield_uploads` (ephemeral across cold starts). For permanent media storage in production, configure an external object store.
