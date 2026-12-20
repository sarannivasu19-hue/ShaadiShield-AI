"""SQLAlchemy engine and session management (SQLite locally, PostgreSQL-ready)."""

from __future__ import annotations

import os
from typing import Generator

from sqlalchemy import create_engine, event
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker
from sqlalchemy.pool import NullPool

from app.config import get_settings

settings = get_settings()

def normalize_database_url(url: str) -> str:
    if url.startswith("postgres://"):
        return "postgresql+psycopg://" + url[len("postgres://"):]
    if url.startswith("postgresql://"):
        return "postgresql+psycopg://" + url[len("postgresql://"):]
    return url


raw_db_url = normalize_database_url(settings.database_url)

is_sqlite = raw_db_url.startswith("sqlite")
connect_args = {"check_same_thread": False, "timeout": 30} if is_sqlite else {}

engine_kwargs = {"connect_args": connect_args, "pool_pre_ping": True, "future": True}
if not is_sqlite:
    if os.getenv("VERCEL"):
        # Serverless functions should use NullPool with Neon's pooled connection string
        engine_kwargs["poolclass"] = NullPool
    else:
        engine_kwargs["pool_size"] = 5
        engine_kwargs["max_overflow"] = 10

engine = create_engine(raw_db_url, **engine_kwargs)

if is_sqlite:
    @event.listens_for(engine, "connect")
    def _set_sqlite_pragma(dbapi_connection, _connection_record):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON;")
        cursor.execute("PRAGMA journal_mode=WAL;")
        cursor.execute("PRAGMA busy_timeout=15000;")
        cursor.close()


SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine, class_=Session)


class Base(DeclarativeBase):
    pass


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def _apply_safe_sqlite_migrations() -> None:
    """Safely add new columns to existing SQLite tables without deleting existing records."""
    if not is_sqlite:
        return

    alterations = {
        "organizers": [
            ("username", "VARCHAR(80)"),
            ("role", "VARCHAR(24) DEFAULT 'ORGANIZER'"),
            ("is_active", "BOOLEAN DEFAULT 1"),
            ("must_change_password", "BOOLEAN DEFAULT 0"),
            ("token_version", "INTEGER DEFAULT 0"),
            ("email_verified", "BOOLEAN DEFAULT 0"),
            ("verification_token", "VARCHAR(128)"),
            ("reset_token", "VARCHAR(128)"),
            ("reset_token_expires_at", "DATETIME"),
        ],
        "events": [
            ("bride_father_name", "VARCHAR(120)"),
            ("bride_mother_name", "VARCHAR(120)"),
            ("groom_father_name", "VARCHAR(120)"),
            ("groom_mother_name", "VARCHAR(120)"),
            ("primary_wedding_person", "VARCHAR(24) DEFAULT 'BRIDE'"),
            ("auto_welcome_enabled", "BOOLEAN DEFAULT 1"),
            (
                "common_welcome_message",
                "TEXT DEFAULT 'Welcome to our wedding celebration! We are happy to have you with us. Please check your assigned table and enjoy the celebration.'",
            ),
            ("end_date", "VARCHAR(32)"),
            ("duration_days", "INTEGER DEFAULT 1"),
            ("expected_guests", "INTEGER DEFAULT 100"),
            ("expected_children", "INTEGER DEFAULT 0"),
            ("guests_requiring_accommodation", "INTEGER DEFAULT 0"),
            ("guests_requiring_transport", "INTEGER DEFAULT 0"),
            ("winter_mode_enabled", "BOOLEAN DEFAULT 1"),
            ("location_details", "TEXT DEFAULT ''"),
        ],
        "guests": [
            ("first_login_at", "DATETIME"),
            ("personalized_welcome_sent", "BOOLEAN DEFAULT 0"),
            ("common_welcome_sent", "BOOLEAN DEFAULT 0"),
            ("requires_accommodation", "BOOLEAN DEFAULT 0"),
            ("requires_transport", "BOOLEAN DEFAULT 0"),
            ("children_count", "INTEGER DEFAULT 0"),
            ("attending_days_json", "TEXT DEFAULT '[1]'"),
        ],
        "voice_messages": [
            ("original_filename", "VARCHAR(260)"),
            ("transcription_status", "VARCHAR(32) DEFAULT 'MANUAL_DEMO'"),
        ],
    }

    with engine.begin() as conn:
        for table_name, columns in alterations.items():
            existing_rows = conn.exec_driver_sql(f"PRAGMA table_info({table_name})").fetchall()
            existing_cols = {row[1] for row in existing_rows}
            for col_name, col_def in columns:
                if col_name not in existing_cols:
                    conn.exec_driver_sql(
                        f"ALTER TABLE {table_name} ADD COLUMN {col_name} {col_def}"
                    )

        indexes = [
            "CREATE UNIQUE INDEX IF NOT EXISTS ix_organizers_username ON organizers (username)",
            "CREATE INDEX IF NOT EXISTS ix_events_organizer_id ON events (organizer_id)",
            "CREATE INDEX IF NOT EXISTS ix_guests_event_id ON guests (event_id)",
            "CREATE INDEX IF NOT EXISTS ix_notifications_guest_id ON notifications (guest_id)",
            "CREATE INDEX IF NOT EXISTS ix_weather_advisories_event_id ON weather_advisories (event_id)",
            "CREATE INDEX IF NOT EXISTS ix_thank_you_deliveries_guest_id ON thank_you_deliveries (guest_id)",
        ]
        for idx_sql in indexes:
            conn.exec_driver_sql(idx_sql)


def verify_db_connection() -> bool:
    """Verify database connectivity with SELECT 1 without logging credentials."""
    with engine.connect() as conn:
        conn.exec_driver_sql("SELECT 1")
    return True


def init_db() -> None:
    """Verify DB connection; create tables automatically only outside production."""
    from app.models import entities, thank_you_winter  # noqa: F401

    verify_db_connection()
    if get_settings().app_mode == "production":
        # Production schema is managed via Alembic (`alembic upgrade head`) to prevent
        # concurrent cold-start DDL races (e.g. pg_type_typname_nsp_index on Vercel/Neon).
        return

    Base.metadata.create_all(bind=engine)
    _apply_safe_sqlite_migrations()
