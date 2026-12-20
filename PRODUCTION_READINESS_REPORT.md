# ShaadiShield AI — Production Readiness Report

## 1. Production Configuration & Security Enforcement
- **Strict Production Mode (`backend/app/config.py`)**:
  - When `APP_MODE=production`, the app **refuses to start** (`RuntimeError`) if `APP_SECRET_KEY` is left as the dev default (or `< 16` chars) or if `DATABASE_URL` is missing or points to `sqlite://`.
  - In `production`, `seed_database()` is never executed; only `init_db()` and `ensure_default_admin(db)` run.
- **Database & Alembic Migrations (`backend/alembic/`, `backend/app/database/session.py`)**:
  - Configured `psycopg[binary]>=3.2.0` and `alembic>=1.13.0`.
  - `session.py` normalizes `postgres://` / `postgresql://` to `postgresql+psycopg://`, uses `NullPool` when `VERCEL` is set (serverless-safe with Neon pooled URLs), and `pool_size=5, max_overflow=10` otherwise.
  - Added `alembic.ini`, `alembic/env.py`, and `alembic/versions/0001_initial_schema.py` (idempotent `Base.metadata.create_all`).
- **Production-Aware UI (`LandingPage.tsx`, `GuestDashboardPage.tsx`)**:
  - `LandingPage.tsx` fetches `/api/health` and hides the `EVT1001` demo preview button & demo badge when `app_mode === "production"`.
  - `GuestDashboardPage.tsx` redirects expired/invalid guest sessions to `/` instead of a hardcoded demo QR link.
- **Storage & Real-Time Polling**:
  - `UPLOAD_DIR` defaults to `/tmp/shaadishield_uploads` when `VERCEL` is set (ephemeral across cold starts until external object storage is configured).
  - `getWsUrl()` disables direct WebSockets when `VITE_API_BASE_URL` is set without `VITE_WS_BASE_URL`, falling back to HTTP polling + announcement-history recovery.

## 2. Verification Results
- **Backend & AWS SAM (`pytest tests ..\aws-sam\tests -v`)**: **27 passed, 0 failed** (including `test_production_mode_rejects_sqlite_and_weak_secret` & `test_alembic_upgrade_head_creates_all_tables`).
- **Frontend (`npx tsc --noEmit` & `npm run build`)**: **PASSED** (0 errors).
- **Playwright Chromium E2E (`scripts/e2e_browser_test.py`)**: **15 / 15 PASSED**.

## 3. Remaining Manual Deployment Tasks
1. **Neon PostgreSQL**: Create free database in Neon Console, copy `DATABASE_URL` (`?sslmode=require`), and optionally run `alembic upgrade head`.
2. **Vercel Backend**: Import GitHub repo with Root Directory = `backend`; set `APP_MODE=production`, strong `APP_SECRET_KEY`, `DATABASE_URL`, `CORS_ORIGINS`, `PUBLIC_FRONTEND_URL`, `DEFAULT_ADMIN_USERNAME`, and `DEFAULT_ADMIN_PASSWORD`.
3. **AWS Amplify Frontend**: Connect GitHub repo (Amplify Basic free plan, `amplify.yml`), set `VITE_API_BASE_URL` to the Vercel backend URL, and add the SPA `/* -> /index.html` (`200`) rewrite rule.
4. **First-Login Admin Password Change**: Sign in on the deployed frontend with your `DEFAULT_ADMIN_USERNAME` / `DEFAULT_ADMIN_PASSWORD` and complete the forced `/change-password` update.
5. **Optional Permanent Media Storage**: Configure an external object store (e.g., S3) if uploaded voice/photo files must persist across Vercel cold starts.
