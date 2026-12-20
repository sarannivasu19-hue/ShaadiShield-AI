# Phase 5B — Final Deployment Architecture Report

## 1. Architecture Summary
- **Frontend**: AWS Amplify Hosting (Basic Free Plan) — `amplify.yml`, `VITE_API_BASE_URL`, SPA fallback rewrite.
- **Backend**: Vercel Python Functions (Hobby Free Plan) — `backend/vercel.json`, `backend/.vercelignore`, `backend/api/index.py`, `backend/requirements.txt` (`psycopg[binary]`).
- **Database**: Neon PostgreSQL Free — `DATABASE_URL` normalized automatically in `backend/app/database/session.py`; local SQLite preserved.
- **AWS Resources**: Zero EC2, RDS, S3, Cognito, DynamoDB, SNS, or SQS resources created. Local AWS SAM `WinterAdvisoryFunction` preserved.

## 2. Compatibility Problems Identified & Resolved
1. **Vercel Serverless WebSockets**: Vercel Python Functions cannot hold persistent WebSocket connections. Updated `getWsUrl()` (`frontend/src/services/api.ts`) and `GuestDashboardPage.tsx` / `OrganizerDashboard.tsx` to fall back cleanly to HTTP polling + announcement-history recovery when `VITE_WS_BASE_URL` is unset.
2. **Vercel Read-Only Filesystem**: Updated `backend/app/config.py` so `UPLOAD_DIR` defaults to `/tmp/shaadishield_uploads` when `VERCEL` env var is present (avoiding `PermissionError` on startup; `/tmp` files are ephemeral across cold starts).
3. **PostgreSQL Driver & URL Normalization**: Added `psycopg[binary]>=3.2.0` to `backend/requirements.txt` and normalized `postgres://` / `postgresql://` to `postgresql+psycopg://` in `session.py`.

## 3. Verification Status
- **Local Backend & AWS SAM (`pytest tests ..\aws-sam\tests -v`)**: **LOCALLY VERIFIED** (`25 passed, 0 failed`).
- **Frontend TypeScript & Build (`npx tsc --noEmit` & `npm run build`)**: **LOCALLY VERIFIED** (0 errors).
- **Playwright Chromium E2E (`scripts/e2e_browser_test.py`)**: **LOCALLY VERIFIED** (`15 / 15 passed`).
- **Live Cloud Deployment (Amplify / Vercel / Neon)**: **NOT DEPLOYED YET** (stopped per user instruction; no external accounts or paid resources created).
