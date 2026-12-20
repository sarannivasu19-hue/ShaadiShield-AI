# ShaadiShield AI — Smart Wedding Guest Management & Communication Platform

ShaadiShield AI is a full-stack, working wedding management prototype where **one Organizer** can create wedding events, generate **one unique QR code per event**, automatically allocate **individual consecutive seats**, and broadcast **real-time personalized text, voice, translated, and weather-triggered announcements** to all confirmed Guests simultaneously.

## 1. Architecture
- **Frontend (`frontend/`)**: React 18, TypeScript, Vite, Tailwind CSS, React Router, TanStack Query, Lucide Icons.
- **Backend (`backend/`)**: Python, FastAPI, SQLAlchemy 2, Pydantic, WebSockets, QR code generation (`qrcode` + Pillow).
- **Database**: SQLite in Local Demo Mode (`shaadishield.db`), PostgreSQL/Aurora-compatible schema with 15 relational tables (`organizers`, `events`, `invitations`, `guests`, `guest_members`, `tables`, `seats`, `seat_assignments`, `announcements`, `voice_messages`, `transcriptions`, `translations`, `notifications`, `attendance`, `audit_logs`).
- **AWS Adapters (`backend/app/services/adapters.py`)**: `S3StorageService`, `TranscriptionService`, `TranslationService`, `WeatherService`, `NotificationService`, and `QueueService` — runs in Local Demo Mode with zero AWS credentials required.

## 2. Demo Credentials & URLs
- **Frontend**: `http://localhost:5174`
- **Backend API & Docs**: `http://127.0.0.1:8001/docs`
- **Demo Organizer Login**: `organizer@shaadishield.com` / `Demo@12345`
- **Demo Event**: `EVT1001` — *Arun & Priya Wedding* (10 tables × 10 seats = 100 seats, 15 seeded Guests)
- **Demo Guest QR Registration Link**: `http://localhost:5174/register/EVT1001?token=evt1001-arun-priya-demo`

## 3. Running Locally

### Backend (Port 8001)
```powershell
cd shaadishield-ai\backend
.\.venv\Scripts\uvicorn.exe app.main:app --reload --port 8001
```
The database initializes and seeds automatically on first startup in `APP_MODE=local_demo`.

### Frontend (Port 5174)
```powershell
cd shaadishield-ai\frontend
npm install
npm run dev
```

### Automated Tests (Tests 1–16)
```powershell
cd shaadishield-ai\backend
.\.venv\Scripts\pytest.exe -v
```

## 4. Core Workflows
1. **Single Event QR Code**: Organizer opens **QR Registration** to view, download, copy, or preview the unique event QR. Zero Guest PII is stored inside the QR.
2. **Guest Registration & Seat Allocation**: Scanning the QR opens `/register/{eventId}?token=...`. Confirming registration creates individual `guest_members` rows and atomically runs `allocate_seats_for_guest` (prefers consecutive seats at the same table, mutex-locked for SQLite and `SELECT ... FOR UPDATE` for PostgreSQL).
3. **Personalized Broadcasts & WebSockets**: In **Communication Center**, Organizer uses `{guest_name}`, `{table_number}`, `{seat_numbers}`, and `{event_name}` placeholders, previews personalized text, and broadcasts live over `/ws/events/{event_id}`. Offline guests retrieve queued messages when returning.
4. **Voice Announcements**: Record audio via browser MediaRecorder API or upload an audio file. Clearly labelled demo mode lets the Organizer supply/edit the transcript (no fabricated AI transcripts).
5. **Weather Alerts**: Manual weather entry or optional live Open-Meteo lookup generates a suggested advisory. **Organizer approval is strictly required** before broadcasting.
6. **Attendance Check-In**: Reception staff search by name/mobile and check guests in (duplicate check-ins rejected with `409 Conflict`).

## 5. Enabling AWS Mode (Optional)
Copy `.env.example` to `.env` and configure `APP_MODE=aws`, `DATABASE_URL` (Aurora PostgreSQL), `STORAGE_PROVIDER=s3`, `TRANSCRIPTION_PROVIDER=aws_transcribe`, `TRANSLATION_PROVIDER=aws_translate`, `NOTIFICATION_PROVIDER=aws_sns`, and `AWS_SQS_QUEUE_URL`.
