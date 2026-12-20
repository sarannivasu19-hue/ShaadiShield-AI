"""Organizer and Platform Administrator authentication routes."""

from __future__ import annotations

import secrets
import uuid
from datetime import datetime, timedelta, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database.session import get_db
from app.middleware.security import (
    bearer_scheme,
    create_access_token,
    create_refresh_token,
    decode_access_token,
    get_current_organizer,
    hash_password,
    rate_limit_dep,
    revoke_token,
    verify_password,
    write_audit_log,
)
from app.models.entities import Organizer
from app.schemas import OrganizerLoginRequest

router = APIRouter(prefix="/api/auth", tags=["Authentication"])


class OrganizerRegisterRequest(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=120)
    email: str = Field(..., min_length=3, max_length=160)
    password: str = Field(..., min_length=6, max_length=128)
    organization_name: str = Field(default="ShaadiShield Events", min_length=2, max_length=160)
    phone: Optional[str] = Field(default=None, max_length=32)


class RefreshTokenRequest(BaseModel):
    refresh_token: str


class VerifyEmailRequest(BaseModel):
    token: str


class ForgotPasswordRequest(BaseModel):
    email: str = Field(..., min_length=3, max_length=160)


class ResetPasswordRequest(BaseModel):
    token: str
    new_password: str = Field(..., min_length=6, max_length=128)


class ChangePasswordRequest(BaseModel):
    current_password: str = Field(..., min_length=1, max_length=128)
    new_password: str = Field(..., min_length=8, max_length=128)


def _validate_strong_password(password: str) -> None:
    import re

    if len(password) < 8:
        raise HTTPException(status_code=400, detail="New password must be at least 8 characters long.")
    if not re.search(r"[A-Z]", password):
        raise HTTPException(status_code=400, detail="New password must contain at least one uppercase letter.")
    if not re.search(r"[a-z]", password):
        raise HTTPException(status_code=400, detail="New password must contain at least one lowercase letter.")
    if not re.search(r"\d", password):
        raise HTTPException(status_code=400, detail="New password must contain at least one digit.")
    if not re.search(r"[^A-Za-z0-9]", password):
        raise HTTPException(status_code=400, detail="New password must contain at least one special character.")


def ensure_default_admin(db: Session) -> None:
    """Create initial ADMIN from env vars only if that admin username does not already exist."""
    import os

    username = os.getenv("DEFAULT_ADMIN_USERNAME", "").strip()
    password = os.getenv("DEFAULT_ADMIN_PASSWORD", "")
    if not username or not password:
        return

    existing = (
        db.query(Organizer)
        .filter((Organizer.username == username) | (Organizer.email == username.lower()))
        .first()
    )
    if existing:
        return

    admin_email = username if "@" in username else f"{username.lower()}@shaadishield.local"
    if db.query(Organizer).filter(Organizer.email == admin_email).first():
        return

    db.add(
        Organizer(
            id=f"ADM{uuid.uuid4().hex[:8].upper()}",
            username=username,
            full_name="Platform Administrator",
            email=admin_email,
            password_hash=hash_password(password),
            organization_name="ShaadiShield Platform",
            role="ADMIN",
            is_active=True,
            must_change_password=True,
            token_version=0,
            email_verified=True,
            is_demo=False,
        )
    )
    from sqlalchemy.exc import IntegrityError

    try:
        db.commit()
    except IntegrityError:
        # Another concurrent serverless worker created the initial Admin first
        db.rollback()


def _serialize_user(org: Organizer) -> dict:
    return {
        "id": org.id,
        "username": org.username,
        "full_name": org.full_name,
        "email": org.email,
        "organization_name": org.organization_name,
        "phone": org.phone,
        "role": org.role or "ORGANIZER",
        "is_active": bool(org.is_active),
        "must_change_password": bool(org.must_change_password),
        "email_verified": bool(org.email_verified),
        "is_demo": org.is_demo,
    }


@router.post("/register", status_code=status.HTTP_201_CREATED, dependencies=[Depends(rate_limit_dep(20, 60))])
def organizer_register(payload: OrganizerRegisterRequest, db: Session = Depends(get_db)):
    email = payload.email.strip().lower()
    if "@" not in email or "." not in email.split("@")[-1]:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Valid email address required")
    existing = db.query(Organizer).filter(Organizer.email == email).first()
    if existing:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="An account with this email already exists")

    settings = get_settings()
    verification_token = secrets.token_urlsafe(24)
    org = Organizer(
        id=f"ORG{uuid.uuid4().hex[:8].upper()}",
        full_name=payload.full_name.strip(),
        email=email,
        password_hash=hash_password(payload.password),
        organization_name=payload.organization_name.strip(),
        phone=payload.phone.strip() if payload.phone else None,
        role="ORGANIZER",
        is_active=True,
        email_verified=False,
        verification_token=verification_token,
        is_demo=False,
    )
    db.add(org)
    db.flush()
    write_audit_log(db, "ORGANIZER", org.id, "REGISTER", f"Organizer registered: {org.email}")
    db.commit()
    db.refresh(org)

    claims = {"sub": org.id, "role": org.role, "email": org.email, "tv": org.token_version or 0}
    resp = {
        "access_token": create_access_token(claims),
        "refresh_token": create_refresh_token(claims),
        "token_type": "bearer",
        "role": org.role,
        "organizer": _serialize_user(org),
    }
    if settings.app_mode in ("local", "local_demo"):
        resp["verification_token"] = verification_token
    return resp


@router.post("/login", dependencies=[Depends(rate_limit_dep(30, 60))])
def organizer_login(payload: OrganizerLoginRequest, db: Session = Depends(get_db)):
    ident = payload.email.strip()
    ident_lower = ident.lower()
    org = (
        db.query(Organizer)
        .filter((Organizer.email == ident_lower) | (Organizer.username == ident))
        .first()
    )
    if not org or not verify_password(payload.password, org.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username/email or password",
        )
    if not org.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="This account has been deactivated by an administrator.",
        )

    role = org.role or "ORGANIZER"
    claims = {"sub": org.id, "role": role, "email": org.email, "tv": org.token_version or 0}
    token = create_access_token(claims)
    refresh_tok = create_refresh_token(claims)
    write_audit_log(db, role, org.id, "LOGIN", f"User logged in: {org.username or org.email}")
    db.commit()

    return {
        "access_token": token,
        "refresh_token": refresh_tok,
        "token_type": "bearer",
        "expires_in": 86400 * 7,
        "role": role,
        "must_change_password": bool(org.must_change_password),
        "organizer": _serialize_user(org),
    }


@router.post("/refresh")
def refresh_session(payload: RefreshTokenRequest, db: Session = Depends(get_db)):
    claims = decode_access_token(payload.refresh_token)
    if claims.get("token_type") != "refresh":
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid refresh token")
    org = db.query(Organizer).filter(Organizer.id == claims.get("sub")).first()
    if not org or not org.is_active:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Account unavailable")

    new_claims = {"sub": org.id, "role": org.role or "ORGANIZER", "email": org.email, "tv": org.token_version or 0}
    return {
        "access_token": create_access_token(new_claims),
        "refresh_token": create_refresh_token(new_claims),
        "token_type": "bearer",
        "expires_in": 86400 * 7,
        "role": org.role or "ORGANIZER",
    }


@router.post("/change-password")
def change_password(
    payload: ChangePasswordRequest,
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
    org: Organizer = Depends(get_current_organizer),
    db: Session = Depends(get_db),
):
    if not verify_password(payload.current_password, org.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Current password is incorrect")
    if payload.current_password == payload.new_password:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="New password must differ from current password")

    _validate_strong_password(payload.new_password)

    org.password_hash = hash_password(payload.new_password)
    org.must_change_password = False
    org.token_version = int(org.token_version or 0) + 1
    if credentials and credentials.credentials:
        revoke_token(credentials.credentials)
    write_audit_log(db, org.role or "ORGANIZER", org.id, "CHANGE_PASSWORD", f"Password changed: {org.username or org.email}")
    db.commit()

    new_claims = {"sub": org.id, "role": org.role or "ORGANIZER", "email": org.email, "tv": org.token_version}
    return {
        "changed": True,
        "access_token": create_access_token(new_claims),
        "refresh_token": create_refresh_token(new_claims),
        "role": org.role or "ORGANIZER",
        "must_change_password": False,
    }


@router.post("/logout")
def logout_session(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
    org: Organizer = Depends(get_current_organizer),
    db: Session = Depends(get_db),
):
    if credentials and credentials.credentials:
        revoke_token(credentials.credentials)
    write_audit_log(db, org.role or "ORGANIZER", org.id, "LOGOUT", f"User logged out: {org.email}")
    db.commit()
    return {"logged_out": True}


@router.post("/verify-email")
def verify_email(payload: VerifyEmailRequest, db: Session = Depends(get_db)):
    org = db.query(Organizer).filter(Organizer.verification_token == payload.token.strip()).first()
    if not org:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid verification token")
    org.email_verified = True
    org.verification_token = None
    write_audit_log(db, org.role or "ORGANIZER", org.id, "VERIFY_EMAIL", f"Email verified: {org.email}")
    db.commit()
    return {"verified": True, "email": org.email}


@router.post("/forgot-password", dependencies=[Depends(rate_limit_dep(15, 60))])
def forgot_password(payload: ForgotPasswordRequest, db: Session = Depends(get_db)):
    settings = get_settings()
    email = payload.email.strip().lower()
    org = db.query(Organizer).filter(Organizer.email == email).first()
    if not org:
        return {"message": "If an account exists for that email, reset instructions have been prepared."}

    token = secrets.token_urlsafe(24)
    org.reset_token = token
    org.reset_token_expires_at = datetime.now(timezone.utc) + timedelta(minutes=30)
    write_audit_log(db, org.role or "ORGANIZER", org.id, "FORGOT_PASSWORD", f"Password reset requested: {org.email}")
    db.commit()

    resp = {"message": "If an account exists for that email, reset instructions have been prepared."}
    if settings.app_mode in ("local", "local_demo"):
        resp["reset_token"] = token
    return resp


@router.post("/reset-password")
def reset_password(payload: ResetPasswordRequest, db: Session = Depends(get_db)):
    org = db.query(Organizer).filter(Organizer.reset_token == payload.token.strip()).first()
    if not org or not org.reset_token_expires_at:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid or expired reset token")
    exp = org.reset_token_expires_at
    if exp.tzinfo is None:
        exp = exp.replace(tzinfo=timezone.utc)
    if exp < datetime.now(timezone.utc):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Reset token has expired")

    org.password_hash = hash_password(payload.new_password)
    org.reset_token = None
    org.reset_token_expires_at = None
    write_audit_log(db, org.role or "ORGANIZER", org.id, "RESET_PASSWORD", f"Password reset completed: {org.email}")
    db.commit()
    return {"reset": True}


@router.get("/me")
def organizer_me(org: Organizer = Depends(get_current_organizer)):
    settings = get_settings()
    return {
        **_serialize_user(org),
        "app_mode": settings.app_mode,
        "providers": {
            "storage": settings.storage_provider,
            "transcription": settings.transcription_provider,
            "translation": settings.translation_provider,
            "notification": settings.notification_provider,
        },
    }
