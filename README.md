# ShaadiShield AI — Winter Hacks 2026

> **Every Guest. Every Moment. One Seamless Celebration.**

ShaadiShield AI is a full-stack, winter-aware wedding guest management and communication platform built on FastAPI, React, TypeScript, SQLAlchemy, WebSockets, Open-Meteo, and an AWS SAM serverless `WinterAdvisoryFunction`.

---

## 1. Problem Statement
Indian and destination winter weddings often face fragmented guest registration, manual seat allocation errors, delayed announcements across large venues, uncoordinated winter weather disruptions, and no structured post-wedding appreciation or local winter sightseeing guidance for guests.

## 2. Proposed Solution
ShaadiShield AI unifies the entire wedding guest lifecycle around **one secure QR code per event**:
- **Atomic Seat Allocation**: Concurrent-safe consecutive seat assignment with manual reassignment and duplicate prevention.
- **Real-Time Communication**: WebSocket-powered personalized broadcasts (`{guest_name}`, `{table_number}`, `{seat_numbers}`), selected-guest targeting, scheduled announcements, and private guest-organizer chat.
- **Voice Announcements**: Browser `MediaRecorder` recording, local audio storage, playback in guest dashboards, and honest manual/editable transcripts (English, Tamil, Hindi).
- **Winter Weather Intelligence + AWS SAM**: Free Open-Meteo forecast retrieval + `WinterAdvisoryFunction` Lambda evaluation with mandatory Organizer approval before alerting guests.
- **Beyond the Celebration**: *"The wedding ends. The memories continue."* — Post-wedding Thank You & Guest Appreciation keepsakes (with wedding photos & delivery tracking) and curated Winter Experience Recommendations with map directions.

## 3. Technology Stack
- **Frontend**: React 18, TypeScript, Vite, Tailwind CSS, Lucide Icons, React Router, TanStack Query
- **Backend**: Python 3.13, FastAPI, SQLAlchemy 2, Pydantic, WebSockets, `qrcode`, Pillow
- **Database**: SQLite (`shaadishield.db`) for local development; PostgreSQL-compatible SQLAlchemy schema
- **Serverless / Cloud Adapters**: AWS SAM (`aws-sam/template.yaml`, `WinterAdvisoryFunction`), optional adapters for Amazon Cognito, S3, DynamoDB, SQS, SNS

## 4. Features
- Organizer Dashboard with live analytics, pending/confirmed/checked-in guest counts, seat occupancy bars, weather advisory, and recent activity.
- Event Management (create, edit, delete with confirmation, single QR code per event).
- QR Guest Registration, automatic consecutive seat allocation, and manual seat reassignment.
- Communication Center (`CREATED`, `QUEUED`, `DELIVERED`, `READ`, `FAILED` tracking, selected-guest targeting, scheduling, WebSockets).
- Voice Announcements (browser `MediaRecorder` + audio upload + manual transcripts).
- Winter Weather Intelligence (Open-Meteo + AWS SAM `WinterAdvisoryFunction` + Organizer approval).
- Beyond the Celebration (Thank You & Guest Appreciation + Winter Experience Recommendations).
- Attendance Management (manual & QR check-in with duplicate prevention).
- Reports & CSV Exports (Guests, Attendance, Seating, Announcements, Engagement).

## 5. Installation & Local Execution

### Backend (Port 8001)
```powershell
cd backend
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8001
```

### Frontend (Port 5174)
```powershell
cd frontend
npm install
npm run dev
```

### Demo Credentials
- **Frontend**: `http://localhost:5174`
- **API Docs**: `http://127.0.0.1:8001/docs`
- **Demo Organizer**: `organizer@shaadishield.com` / `Demo@12345`
- **Demo QR Link**: `http://localhost:5174/register/EVT1001?token=evt1001-arun-priya-demo`

## 6. AWS Integration (Free-First)
See [AWS_SETUP.md](AWS_SETUP.md) for full details on `aws-sam/template.yaml`, `WinterAdvisoryFunction`, local invocation, and optional cloud adapters (requiring zero AWS credentials locally).

## 7. Architecture
See [ARCHITECTURE.md](ARCHITECTURE.md) for system architecture, database schema, security controls, and WebSocket flows.

## 8. AI Coding Assistant Disclosure
AI coding assistants (Antigravity / Gemini) were used to assist with code structuring, refactoring, test generation, and documentation during development. All code, tests, and local runtime behavior were verified directly.
