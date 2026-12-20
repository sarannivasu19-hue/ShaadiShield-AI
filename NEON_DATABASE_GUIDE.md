# Neon PostgreSQL Free Database Guide

> **Plan:** Neon Free Tier (0.5 GB storage, 100 CU-hrs/mo, zero credit card required).

## 1. Setup
1. Create a free project in **Neon Console**.
2. Copy the **pooled** PostgreSQL connection string (`postgresql://...?sslmode=require`).
3. Set `DATABASE_URL` in Vercel backend environment variables. (`backend/app/database/session.py` automatically normalizes `postgres://` or `postgresql://` to `postgresql+psycopg://` and uses `NullPool` on Vercel.)

## 2. Safe One-Time Alembic Migration Command
Run this once from `backend/` against your Neon `DATABASE_URL` (creates any missing tables without deleting or overwriting existing records):

```powershell
cd backend
$env:DATABASE_URL="<NEON_POSTGRESQL_POOLED_CONNECTION_STRING>"
.\.venv\Scripts\python.exe -m alembic upgrade head
```

Verify current migration revision:
```powershell
.\.venv\Scripts\python.exe -m alembic current
```

## 3. Data Preservation
- `alembic/versions/0001_initial_schema.py` uses `Base.metadata.create_all` (non-destructive) and `downgrade()` is a no-op.
- Demo seeding (`seed_database()`) never runs when `APP_MODE=production`.
