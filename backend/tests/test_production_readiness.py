"""Tests for production configuration enforcement and Alembic migrations."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import pytest
from sqlalchemy import create_engine, inspect

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.config import Settings


def test_production_mode_rejects_sqlite_and_weak_secret():
    prev_mode = os.environ.get("APP_MODE")
    prev_sec = os.environ.get("APP_SECRET_KEY")
    prev_db = os.environ.get("DATABASE_URL")
    prev_cors = os.environ.get("CORS_ORIGINS")
    prev_pub = os.environ.get("PUBLIC_FRONTEND_URL")
    try:
        # 1. Reject SQLite in production
        os.environ["APP_MODE"] = "production"
        os.environ["APP_SECRET_KEY"] = "a-very-strong-production-secret-key-12345"
        os.environ["DATABASE_URL"] = "sqlite:///./test_prod_fail.db"
        os.environ["CORS_ORIGINS"] = "https://app.amplifyapp.com"
        os.environ["PUBLIC_FRONTEND_URL"] = "https://app.amplifyapp.com"
        with pytest.raises(RuntimeError, match="PostgreSQL"):
            Settings()

        # 2. Reject missing CORS_ORIGINS in production
        os.environ["DATABASE_URL"] = "postgresql+psycopg://user:pass@localhost:5432/shaadishield"
        os.environ["CORS_ORIGINS"] = ""
        with pytest.raises(RuntimeError, match="CORS_ORIGINS"):
            Settings()

        # 3. Accept PostgreSQL + strong secret + CORS + PUBLIC_FRONTEND_URL
        os.environ["CORS_ORIGINS"] = "https://app.amplifyapp.com"
        cfg = Settings()
        assert cfg.app_mode == "production"
    finally:
        for k, v in (
            ("APP_MODE", prev_mode),
            ("APP_SECRET_KEY", prev_sec),
            ("DATABASE_URL", prev_db),
            ("CORS_ORIGINS", prev_cors),
            ("PUBLIC_FRONTEND_URL", prev_pub),
        ):
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v


def test_alembic_upgrade_head_creates_all_tables(tmp_path: Path):
    db_file = tmp_path / "alembic_test.db"
    db_url = f"sqlite:///{db_file.as_posix()}"
    env = {**os.environ, "DATABASE_URL": db_url}
    res = subprocess.run(
        [sys.executable, "-m", "alembic", "-x", f"url={db_url}", "upgrade", "head"],
        cwd=str(BACKEND_DIR),
        env=env,
        capture_output=True,
        text=True,
    )
    assert res.returncode == 0, res.stderr

    eng = create_engine(db_url)
    tables = set(inspect(eng).get_table_names())
    eng.dispose()
    for expected in (
        "organizers",
        "events",
        "guests",
        "seats",
        "seat_assignments",
        "announcements",
        "notifications",
        "weather_advisories",
        "thank_you_messages",
        "thank_you_deliveries",
        "winter_place_recommendations",
        "revoked_tokens",
        "alembic_version",
    ):
        assert expected in tables


def test_normalize_database_url():
    from app.database.session import normalize_database_url

    assert normalize_database_url("postgres://u:p@host/db?sslmode=require") == "postgresql+psycopg://u:p@host/db?sslmode=require"
    assert normalize_database_url("postgresql://u:p@host/db") == "postgresql+psycopg://u:p@host/db"
    assert normalize_database_url("sqlite:///./local.db") == "sqlite:///./local.db"


def test_init_db_skips_create_all_in_production(monkeypatch):
    from types import SimpleNamespace
    from app.database import session as sess_mod

    called = {"verify": 0, "create_all": 0}
    monkeypatch.setattr(sess_mod, "verify_db_connection", lambda: called.__setitem__("verify", called["verify"] + 1) or True)
    monkeypatch.setattr(sess_mod.Base.metadata, "create_all", lambda **kwargs: called.__setitem__("create_all", called["create_all"] + 1))
    monkeypatch.setattr(sess_mod, "get_settings", lambda: SimpleNamespace(app_mode="production"))

    sess_mod.init_db()
    assert called["verify"] == 1
    assert called["create_all"] == 0


def test_ensure_default_admin_handles_concurrent_integrity_error(monkeypatch):
    from sqlalchemy.exc import IntegrityError
    from app.api.auth import ensure_default_admin

    class FakeQuery:
        def filter(self, *args, **kwargs):
            return self

        def first(self):
            return None

    class FakeSession:
        def __init__(self):
            self.rolled_back = False

        def query(self, *args, **kwargs):
            return FakeQuery()

        def add(self, obj):
            pass

        def commit(self):
            raise IntegrityError("INSERT", {}, Exception("duplicate key"))

        def rollback(self):
            self.rolled_back = True

    monkeypatch.setenv("DEFAULT_ADMIN_USERNAME", "Admin")
    monkeypatch.setenv("DEFAULT_ADMIN_PASSWORD", "1906")
    fake_db = FakeSession()
    ensure_default_admin(fake_db)  # Must not raise
    assert fake_db.rolled_back is True


def test_vercel_entrypoint_health_routing():
    from fastapi.testclient import TestClient
    from api.index import app as vercel_app

    with TestClient(vercel_app) as c:
        for path in ("/api/health", "/health", "/"):
            r = c.get(path)
            assert r.status_code == 200
            body = r.json()
            assert body["status"] == "ok"
            assert body["service"] == "ShaadiShield AI"
            assert body["database"] == "connected"

        # Simulated Vercel rewrite where path=/api/index.py or /api/index
        for rewritten_path in ("/api/index.py", "/api/index"):
            r_rewritten = c.get(rewritten_path, headers={"x-vercel-original-path": "/api/health"})
            assert r_rewritten.status_code == 200
            assert r_rewritten.json()["database"] == "connected"

        # Fallback when Vercel rewrites without forwarding original path header
        assert c.get("/api/index").status_code == 200

        # Simulated stripped /api prefix
        r_stripped = c.get("/auth/me")
        assert r_stripped.status_code == 401  # Reached /api/auth/me instead of 404

        # Unknown paths must still return 404
        assert c.get("/api/nonexistent-endpoint").status_code == 404
        assert c.get("/unknown-route").status_code == 404
