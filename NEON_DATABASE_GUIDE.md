# Neon PostgreSQL Free Database Guide

> **Plan:** Neon Free Tier (0.5 GB storage, 100 CU-hrs/mo, zero credit card required).

## 1. Setup
1. Create a free project in **Neon Console** (`aws-ap-southeast-1` or nearest region).
2. Copy the pooled or direct PostgreSQL connection string (`postgresql://...?sslmode=require`).
3. Set `DATABASE_URL` in Vercel backend environment variables. (`backend/app/database/session.py` automatically normalizes `postgres://` or `postgresql://` to `postgresql+psycopg://` for SQLAlchemy 2.)

## 2. Safe Migrations & Data Preservation
- On startup, `init_db()` runs `Base.metadata.create_all(bind=engine)` which safely creates any missing tables without dropping or resetting existing production records.
- Local development continues using SQLite (`shaadishield.db`) when `DATABASE_URL` is not set to PostgreSQL.
