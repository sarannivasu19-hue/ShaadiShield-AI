"""Organizer authentication routes."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database.session import get_db
from app.middleware.security import (
    create_access_token,
    get_current_organizer,
    rate_limit_dep,
    verify_password,
    write_audit_log,
)
from app.models.entities import Organizer
from app.schemas import OrganizerLoginRequest

router = APIRouter(prefix="/api/auth", tags=["Authentication"])


@router.post("/login", dependencies=[Depends(rate_limit_dep(30, 60))])
def organizer_login(payload: OrganizerLoginRequest, db: Session = Depends(get_db)):
    email = payload.email.strip().lower()
    org = db.query(Organizer).filter(Organizer.email == email).first()
    if not org or not verify_password(payload.password, org.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )

    token = create_access_token({"sub": org.id, "role": "ORGANIZER", "email": org.email})
    write_audit_log(db, "ORGANIZER", org.id, "LOGIN", f"Organizer logged in: {org.email}")
    db.commit()

    return {
        "access_token": token,
        "token_type": "bearer",
        "role": "ORGANIZER",
        "organizer": {
            "id": org.id,
            "full_name": org.full_name,
            "email": org.email,
            "organization_name": org.organization_name,
            "phone": org.phone,
            "is_demo": org.is_demo,
        },
    }


@router.get("/me")
def organizer_me(org: Organizer = Depends(get_current_organizer)):
    settings = get_settings()
    return {
        "id": org.id,
        "full_name": org.full_name,
        "email": org.email,
        "organization_name": org.organization_name,
        "phone": org.phone,
        "is_demo": org.is_demo,
        "app_mode": settings.app_mode,
        "providers": {
            "storage": settings.storage_provider,
            "transcription": settings.transcription_provider,
            "translation": settings.translation_provider,
            "notification": settings.notification_provider,
        },
    }
