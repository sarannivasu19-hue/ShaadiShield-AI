"""Platform Administrator API routes (strictly ADMIN role only)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database.session import get_db
from app.middleware.security import get_current_admin, write_audit_log
from app.models.entities import Announcement, Attendance, AuditLog, Event, Guest, Organizer
from app.services.adapters import (
    CloudWatchLogger,
    CognitoAuthAdapter,
    DynamoDBAdapter,
    LambdaAdvisoryService,
    NotificationService,
    QueueService,
    S3StorageService,
)

router = APIRouter(prefix="/api/admin", tags=["Platform Administration"])


class AccountStatusRequest(BaseModel):
    is_active: bool


@router.get("/overview")
def admin_overview(
    _admin: Organizer = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    settings = get_settings()
    organizers = db.query(Organizer).order_by(Organizer.created_at.desc()).all()
    events = db.query(Event).order_by(Event.created_at.desc()).all()
    guests = db.query(Guest).order_by(Guest.registered_at.desc()).limit(100).all()
    logs = db.query(AuditLog).order_by(AuditLog.created_at.desc()).limit(50).all()

    total_guests = db.query(Guest).count()
    total_announcements = db.query(Announcement).count()
    total_attendance = db.query(Attendance).count()

    return {
        "stats": {
            "total_users": len(organizers),
            "total_organizers": sum(1 for o in organizers if (o.role or "ORGANIZER") == "ORGANIZER"),
            "total_admins": sum(1 for o in organizers if o.role == "ADMIN"),
            "total_events": len(events),
            "total_guests": total_guests,
            "total_announcements": total_announcements,
            "total_checkins": total_attendance,
        },
        "system_health": {
            "status": "ok",
            "app_mode": settings.app_mode,
            "database_engine": "sqlite" if settings.database_url.startswith("sqlite") else "postgresql",
        },
        "aws_status": {
            "cognito": CognitoAuthAdapter().check_connection(),
            "dynamodb": DynamoDBAdapter().check_connection(),
            "s3_storage": S3StorageService().check_connection(),
            "lambda_winter_advisory": {
                "function": "WinterAdvisoryFunction",
                "mode": LambdaAdvisoryService().evaluate_winter_weather({"condition": "Clear"})["execution_mode"],
                "connected": False,
                "reason": "Executed locally via Python SAM handler; not deployed to AWS Lambda",
            },
            "sqs_queue": QueueService().check_connection(),
            "sns_notifications": NotificationService().check_connection(),
            "cloudwatch": CloudWatchLogger.check_connection(),
        },
        "organizers": [
            {
                "id": o.id,
                "full_name": o.full_name,
                "email": o.email,
                "organization_name": o.organization_name,
                "role": o.role or "ORGANIZER",
                "is_active": bool(o.is_active),
                "email_verified": bool(o.email_verified),
                "is_demo": bool(o.is_demo),
                "created_at": o.created_at.isoformat(),
            }
            for o in organizers
        ],
        "events": [
            {
                "id": e.id,
                "name": e.name,
                "organizer_id": e.organizer_id,
                "event_date": e.event_date,
                "venue_name": e.venue_name,
                "total_capacity": e.total_capacity,
                "weather_status": e.weather_status,
            }
            for e in events
        ],
        "guests": [
            {
                "id": g.id,
                "event_id": g.event_id,
                "full_name": g.full_name,
                "attendee_count": g.attendee_count,
                "status": g.status,
                "registered_at": g.registered_at.isoformat(),
            }
            for g in guests
        ],
        "recent_activity": [
            {
                "id": l.id,
                "actor_type": l.actor_role,
                "actor_id": l.actor_id,
                "action": l.action,
                "details": l.details,
                "created_at": l.created_at.isoformat(),
            }
            for l in logs
        ],
    }


@router.patch("/organizers/{org_id}/status")
def admin_toggle_organizer_status(
    org_id: str,
    payload: AccountStatusRequest,
    admin: Organizer = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    if org_id == admin.id and not payload.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Administrators cannot deactivate their own account.",
        )
    target = db.query(Organizer).filter(Organizer.id == org_id).first()
    if not target:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    target.is_active = payload.is_active
    write_audit_log(
        db, "ADMIN", admin.id, "UPDATE_ACCOUNT_STATUS",
        f"Set {target.email} is_active={payload.is_active}",
    )
    db.commit()
    return {"id": target.id, "is_active": target.is_active}
