# ShaadiShield AI — API Key & Environment Variable Audit

## Executive Summary
**Zero external API keys are required to run ShaadiShield AI locally or in its core production stack (Amplify + Vercel + Neon).**
Every core workflow—authentication, PostgreSQL/SQLite persistence, QR generation, seat allocation, announcements, voice recording/playback, live Open-Meteo weather, Beyond the Celebration, and local AWS SAM `WinterAdvisoryFunction`—operates without any third-party API key.

---

## 1. Component-by-Component Inspection

| # | Area Inspected | External API Key Required? | Details Observed in Codebase |
|---|---|---|---|
| 1 | **Frontend (`frontend/src/`)** | **No** | Uses `fetch()` to `/api/*` (via Vite proxy locally or `VITE_API_BASE_URL` in production) and `WebSocket` (`VITE_WS_BASE_URL` optional, with HTTP polling fallback). Zero third-party API keys. |
| 2 | **Backend (`backend/app/`)** | **No** | FastAPI + SQLAlchemy + Pydantic + `qrcode` + Pillow. `WEATHER_API_KEY` exists in `config.py` (`""` default) and is **never read or sent** anywhere. |
| 3 | **Open-Meteo Weather (`adapters.py`)** | **No** | Calls `https://geocoding-api.open-meteo.com/v1/search` and `https://api.open-meteo.com/v1/forecast` directly via `httpx.AsyncClient` — Open-Meteo's free tier requires **no API key**. |
| 4 | **AWS Service Adapters (`adapters.py`)** | **No** (Optional) | `CognitoAuthAdapter`, `DynamoDBAdapter`, `S3StorageService`, `QueueService`, `NotificationService`, and `CloudWatchLogger` all default to local/zero-cost fallbacks and report `connected: false` unless explicitly configured. |
| 5 | **AWS SAM Lambda (`aws-sam/`)** | **No** | All 5 Python Lambda handlers (`WinterAdvisoryFunction`, etc.) use Python stdlib only and run locally without AWS credentials. |
| 6 | **Authentication & JWT (`security.py`, `auth.py`)** | **No external key** | Uses PBKDF2-HMAC-SHA256 + HS256 JWT signed with `APP_SECRET_KEY` (has a local dev default; must be set to a random secret in `APP_MODE=production`). |
| 7 | **Database (`session.py`)** | **Local: No / Prod: Connection String** | Local uses SQLite (`shaadishield.db`). Production (Neon PostgreSQL) requires `DATABASE_URL` (a DB connection string, not an API key). |
| 8 | **Voice Recording & Playback (`communications.py`)** | **No** | Browser `MediaRecorder` records audio; backend stores bytes in `UPLOAD_DIR` and serves via `FileResponse`. Manual/editable transcripts are used (Amazon Transcribe is not required). |
| 9 | **Image & Audio Storage (`thank_you_winter.py`, `adapters.py`)** | **No** | Stored locally in `uploads/` (or `/tmp/shaadishield_uploads` on Vercel; note `/tmp` on Vercel is ephemeral across cold starts without external storage like S3). |

---

## 2. Complete Environment Variable Classification

| Variable | Classification | Default / Example | Purpose |
|---|---|---|---|
| `APP_MODE` | **Optional** (Local) / **Required for Production** (`production`) | `local_demo` | Enables demo seeding locally; enforces strong `APP_SECRET_KEY` in `production`. |
| `APP_SECRET_KEY` | **Not Required** (Local) / **Required for Production** | `dev-only-...` | Signs HS256 JWT access & refresh tokens (`config.py` raises `RuntimeError` if left default in `production`). |
| `DATABASE_URL` | **Not Required** (Local) / **Required for Production** | `sqlite:///./shaadishield.db` | SQLite locally; Neon PostgreSQL connection string in production. |
| `CORS_ORIGINS` | **Not Required** (Local) / **Required for Production** | `http://localhost:5174,...` | Allowed frontend origins (must include Amplify HTTPS URL in production). |
| `PUBLIC_FRONTEND_URL` | **Not Required** (Local) / **Required for Production** | `http://localhost:5174` | Base URL embedded in generated event QR registration links. |
| `VITE_API_BASE_URL` | **Not Required** (Local) / **Required for Production** | `""` | Vercel backend HTTPS URL for Amplify-hosted frontend. |
| `DEFAULT_ADMIN_USERNAME` | **Optional** (Local) / **Required on First Prod Boot** | `""` (e.g. `Admin`) | Creates initial `ADMIN` user once if not already present. |
| `DEFAULT_ADMIN_PASSWORD` | **Optional** (Local) / **Required on First Prod Boot** | `""` | Initial password for default `ADMIN` (must be changed on first login). |
| `UPLOAD_DIR` | **Optional** | `uploads/` or `/tmp/shaadishield_uploads` (Vercel) | Directory for uploaded audio and photo files. |
| `VITE_WS_BASE_URL` | **Not Required** (Optional) | `""` | Only needed if deploying a stateful WebSocket backend; omitted for Vercel (uses polling fallback). |
| `WEATHER_API_BASE_URL` | **Not Required** | `https://api.open-meteo.com/v1/forecast` | Open-Meteo endpoint (no API key needed). |
| `WEATHER_API_KEY` | **Not Required** (Unused) | `""` | Unused placeholder in `config.py`. |
| `STORAGE_PROVIDER`, `TRANSCRIPTION_PROVIDER`, `TRANSLATION_PROVIDER`, `NOTIFICATION_PROVIDER` | **Optional** | `local`, `demo`, `demo`, `in_app` | Provider switches; zero-cost local defaults active. |
| `AWS_REGION`, `AWS_S3_BUCKET`, `AWS_SQS_QUEUE_URL`, `AWS_SNS_TOPIC_ARN`, `AWS_COGNITO_USER_POOL_ID`, `AWS_COGNITO_CLIENT_ID`, `AWS_DYNAMODB_TABLE`, `AWS_CLOUDWATCH_LOG_GROUP` | **Optional** (Only if enabling AWS services) | `""` | Optional AWS resource identifiers; not required for Amplify + Vercel + Neon. |
