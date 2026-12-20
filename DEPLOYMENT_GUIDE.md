# ShaadiShield AI — Deployment Guide

## 1. Local Development
- **Backend (Port 8001)**:
  ```powershell
  cd backend
  .\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8001
  ```
- **Frontend (Port 5174)**:
  ```powershell
  cd frontend
  npm install
  npm run dev
  ```

## 2. Docker Compose
```bash
docker compose up --build
```
Uses `backend/Dockerfile`, `frontend/Dockerfile`, and `docker-compose.yml`.

## 3. Deploying on Render (Using `render.yaml`)
1. Connect the GitHub repository (`ShaadiShield-AI`) in Render -> **New Blueprint** (`render.yaml`).
2. **Backend Web Service (`shaadishield-backend`)**:
   - Root Directory: `backend`, Build: `pip install -r requirements.txt`, Start: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`.
   - Set `APP_MODE=production`, strong `APP_SECRET_KEY`, `DATABASE_URL` (PostgreSQL), `CORS_ORIGINS`, and `PUBLIC_FRONTEND_URL`.
3. **Frontend Static Site (`shaadishield-frontend`)**:
   - Root Directory: `frontend`, Build: `npm ci && npm run build`, Publish: `dist`.
   - Set `VITE_API_BASE_URL` to your `shaadishield-backend` URL (e.g. `https://shaadishield-backend.onrender.com`).
   - `render.yaml` configures `/* -> /index.html` rewrite so direct refreshes on `/organizer`, `/admin`, `/guest`, or `/register/:eventId` work without 404s.

## 4. Database Backup & Restore (SQLite)
- **Backup**: `sqlite3 backend/shaadishield.db ".backup backup.db"`
- **Restore**: Replace `backend/shaadishield.db` before starting `uvicorn`.

## 5. AWS SAM (Optional, Free-First)
Do not run `sam deploy` unless you have reviewed AWS Free Tier limits and explicitly intend to provision cloud resources.
