"""Security, password hashing, signed tokens, rate limiting, and audit helpers."""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import secrets
import threading
import time
import uuid
from typing import Any, Dict, Optional

from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database.session import get_db
from app.models.entities import AuditLog, Guest, Organizer

bearer_scheme = HTTPBearer(auto_error=False)


def _b64url_encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _b64url_decode(data: str) -> bytes:
    pad = "=" * ((4 - len(data) % 4) % 4)
    return base64.urlsafe_b64decode(data + pad)


def hash_password(password: str, salt: str | None = None) -> str:
    actual_salt = salt or secrets.token_hex(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), actual_salt.encode("utf-8"), 120_000)
    return f"pbkdf2_sha256${actual_salt}${dk.hex()}"


def verify_password(password: str, stored_hash: str) -> bool:
    try:
        scheme, salt, expected = stored_hash.split("$", 2)
        if scheme != "pbkdf2_sha256":
            return False
        dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), 120_000)
        return hmac.compare_digest(dk.hex(), expected)
    except ValueError:
        return False


def hash_guest_token(raw_token: str) -> str:
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


def create_access_token(payload: Dict[str, Any], expires_in: int = 86400 * 7) -> str:
    settings = get_settings()
    now = int(time.time())
    header = {"alg": "HS256", "typ": "JWT"}
    body = {**payload, "iat": now, "exp": now + expires_in}
    h = _b64url_encode(json.dumps(header, separators=(",", ":")).encode("utf-8"))
    p = _b64url_encode(json.dumps(body, separators=(",", ":")).encode("utf-8"))
    sig = hmac.new(settings.app_secret_key.encode("utf-8"), f"{h}.{p}".encode("ascii"), hashlib.sha256).digest()
    return f"{h}.{p}.{_b64url_encode(sig)}"


def decode_access_token(token: str) -> Dict[str, Any]:
    settings = get_settings()
    parts = token.split(".")
    if len(parts) != 3:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token format")
    h, p, s = parts
    expected = hmac.new(
        settings.app_secret_key.encode("utf-8"), f"{h}.{p}".encode("ascii"), hashlib.sha256
    ).digest()
    try:
        if not hmac.compare_digest(_b64url_decode(s), expected):
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token signature")
        payload = json.loads(_b64url_decode(p).decode("utf-8"))
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Malformed token") from exc

    if int(payload.get("exp", 0)) < int(time.time()):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Token expired")
    return payload


def get_current_organizer(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> Organizer:
    if not credentials or not credentials.credentials:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Organizer authentication required")
    claims = decode_access_token(credentials.credentials)
    if claims.get("role") != "ORGANIZER":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Organizer access only")
    org = db.query(Organizer).filter(Organizer.id == claims.get("sub")).first()
    if not org:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Organizer account not found")
    return org


def get_current_guest(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> Guest:
    if not credentials or not credentials.credentials:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Guest access token required")
    raw = credentials.credentials
    # Support either signed JWT or opaque guest token
    guest: Optional[Guest] = None
    if raw.count(".") == 2:
        claims = decode_access_token(raw)
        if claims.get("role") != "GUEST":
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Guest access only")
        guest = db.query(Guest).filter(Guest.id == claims.get("sub")).first()
    else:
        token_hash = hash_guest_token(raw)
        guest = db.query(Guest).filter(Guest.access_token_hash == token_hash).first()

    if not guest:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid guest session")
    return guest


# Simple thread-safe sliding-window rate limiter
_rate_lock = threading.Lock()
_rate_buckets: Dict[str, list[float]] = {}


def check_rate_limit(key: str, max_requests: int = 30, window_seconds: int = 60) -> None:
    now = time.time()
    with _rate_lock:
        timestamps = [t for t in _rate_buckets.get(key, []) if now - t < window_seconds]
        if len(timestamps) >= max_requests:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Too many requests. Please wait a moment and try again.",
            )
        timestamps.append(now)
        _rate_buckets[key] = timestamps


def rate_limit_dep(max_requests: int = 30, window_seconds: int = 60):
    def _checker(request: Request) -> None:
        client_ip = request.client.host if request.client else "unknown"
        check_rate_limit(f"{request.url.path}:{client_ip}", max_requests, window_seconds)

    return _checker


def write_audit_log(
    db: Session,
    actor_role: str,
    actor_id: str,
    action: str,
    details: str = "",
    event_id: str | None = None,
) -> None:
    log = AuditLog(
        id=f"AUD{uuid.uuid4().hex[:10].upper()}",
        event_id=event_id,
        actor_role=actor_role,
        actor_id=actor_id,
        action=action,
        details=details[:1000],
    )
    db.add(log)
