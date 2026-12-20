"""ShaadiShield AI FastAPI application entrypoint."""

from __future__ import annotations

import sys
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Query, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware

# Ensure scripts/ is importable for automatic demo seeding on first run
ROOT_DIR = Path(__file__).resolve().parent.parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from app.api import admin, attendance, auth, chat, communications, events, guests, seating, thank_you_winter
from app.config import get_settings
from app.database.session import SessionLocal, init_db
from app.middleware.security import decode_access_token
from app.models.entities import Event, Guest
from app.websocket.manager import ws_manager

settings = get_settings()


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    db = SessionLocal()
    try:
        auth.ensure_default_admin(db)
    finally:
        db.close()
    if settings.app_mode == "local_demo":
        from scripts.seed_demo import seed_database

        seed_database()
    yield


app = FastAPI(
    title="ShaadiShield AI API",
    description="AI-Powered Smart Wedding Guest Management & Communication Platform.",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(admin.router)
app.include_router(events.router)
app.include_router(guests.router)
app.include_router(seating.router)
app.include_router(communications.router)
app.include_router(attendance.router)
app.include_router(chat.router)
app.include_router(thank_you_winter.router)


@app.get("/", tags=["Health"], include_in_schema=False)
@app.get("/health", tags=["Health"], include_in_schema=False)
@app.get("/api/health", tags=["Health"])
def health():
    from app.database.session import verify_db_connection

    db_status = "connected"
    try:
        verify_db_connection()
    except Exception:
        db_status = "unavailable"

    return {
        "status": "ok" if db_status == "connected" else "degraded",
        "service": "ShaadiShield AI",
        "app_mode": settings.app_mode,
        "database": db_status,
        "providers": {
            "storage": settings.storage_provider,
            "transcription": settings.transcription_provider,
            "translation": settings.translation_provider,
            "notification": settings.notification_provider,
        },
    }


@app.websocket("/ws/events/{event_id}")
async def event_websocket(
    websocket: WebSocket,
    event_id: str,
    token: str = Query(...),
):
    """Event-isolated real-time WebSocket channel for Guests and Organizers."""
    try:
        claims = decode_access_token(token)
        role = claims.get("role")
        actor_id = claims.get("sub")
    except Exception:
        await websocket.close(code=1008)
        return

    if role == "GUEST":
        if claims.get("event_id") != event_id:
            await websocket.close(code=1008)
            return
        db = SessionLocal()
        try:
            exists = db.query(Guest.id).filter(Guest.id == actor_id, Guest.event_id == event_id).first()
            if not exists:
                await websocket.close(code=1008)
                return
        finally:
            db.close()

        await ws_manager.connect_guest(event_id, actor_id, websocket)
        try:
            await websocket.send_json({"type": "CONNECTED", "event_id": event_id, "guest_id": actor_id})
            while True:
                _ = await websocket.receive_text()
        except WebSocketDisconnect:
            await ws_manager.disconnect_guest(event_id, actor_id, websocket)

    elif role == "ORGANIZER":
        db = SessionLocal()
        try:
            evt = db.query(Event.id).filter(Event.id == event_id, Event.organizer_id == actor_id).first()
            if not evt:
                await websocket.close(code=1008)
                return
        finally:
            db.close()

        await ws_manager.connect_organizer(event_id, actor_id, websocket)
        try:
            await websocket.send_json({"type": "CONNECTED", "event_id": event_id, "organizer_id": actor_id})
            while True:
                _ = await websocket.receive_text()
        except WebSocketDisconnect:
            await ws_manager.disconnect_organizer(event_id, actor_id, websocket)
    else:
        await websocket.close(code=1008)
