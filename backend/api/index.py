"""Vercel Python Serverless Function entrypoint for ShaadiShield AI FastAPI."""

from __future__ import annotations

import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.main import app as fastapi_app  # noqa: E402


class VercelASGIPathFix:
    """Normalize Vercel rewritten/stripped paths so FastAPI always sees /api/... routes."""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope.get("type") == "http":
            path = scope.get("path", "/")
            root_path = scope.get("root_path", "")
            headers = {
                k.decode("latin-1").lower(): v.decode("latin-1")
                for k, v in scope.get("headers", [])
            }

            # Recover original path if Vercel forwarded destination /api/index(.py)
            if path in ("/api/index.py", "/api/index", "/index.py", "/index"):
                orig = (
                    headers.get("x-vercel-original-path")
                    or headers.get("x-forwarded-uri")
                    or headers.get("x-invoke-path")
                    or ""
                )
                orig_clean = orig.split("?", 1)[0] if orig else ""
                if orig_clean and orig_clean not in ("/api/index.py", "/api/index", "/index.py", "/index"):
                    path = orig_clean
                else:
                    path = "/api/health"

            # Restore /api prefix if Vercel stripped it
            if (
                path != "/"
                and not path.startswith("/api/")
                and path != "/api"
                and path not in ("/health", "/docs", "/redoc", "/openapi.json")
            ):
                path = f"/api{path}"

            if path != scope.get("path") or root_path:
                scope = {
                    **scope,
                    "path": path,
                    "raw_path": path.encode("utf-8"),
                    "root_path": "",
                }

        await self.app(scope, receive, send)


app = VercelASGIPathFix(fastapi_app)
