"""Application settings loaded from environment variables."""

from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path
from typing import List

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent.parent  # shaadishield-ai/
load_dotenv(BASE_DIR / ".env")


class Settings:
    def __init__(self) -> None:
        self.app_mode: str = os.getenv("APP_MODE", "local").strip().lower()
        self.app_secret_key: str = os.getenv(
            "APP_SECRET_KEY", "dev-only-shaadishield-secret-change-in-production"
        )
        default_db = f"sqlite:///{(BASE_DIR / 'backend' / 'shaadishield.db').as_posix()}"
        self.database_url: str = os.getenv("DATABASE_URL", default_db)

        raw_origins = os.getenv(
            "CORS_ORIGINS",
            "http://localhost:5174,http://127.0.0.1:5174,http://localhost:5173,http://127.0.0.1:5173",
        )
        self.cors_origins: List[str] = [o.strip().rstrip("/") for o in raw_origins.split(",") if o.strip()]
        self.public_frontend_url: str = os.getenv(
            "PUBLIC_FRONTEND_URL", "http://localhost:5174"
        ).rstrip("/")

        default_upload = (
            "/tmp/shaadishield_uploads"
            if os.getenv("VERCEL")
            else str(BASE_DIR / "uploads")
        )
        self.upload_dir: Path = Path(os.getenv("UPLOAD_DIR", default_upload))
        self.upload_dir.mkdir(parents=True, exist_ok=True)

        # Weather
        self.weather_api_key: str = os.getenv("WEATHER_API_KEY", "")
        self.weather_api_base_url: str = os.getenv(
            "WEATHER_API_BASE_URL", "https://api.open-meteo.com/v1/forecast"
        )

        # Provider flags (local demo by default)
        self.storage_provider: str = os.getenv("STORAGE_PROVIDER", "local")
        self.transcription_provider: str = os.getenv("TRANSCRIPTION_PROVIDER", "demo")
        self.translation_provider: str = os.getenv("TRANSLATION_PROVIDER", "demo")
        self.notification_provider: str = os.getenv("NOTIFICATION_PROVIDER", "in_app")

        # AWS (optional, unused in local_demo)
        self.aws_region: str = os.getenv("AWS_REGION", "ap-south-1")
        self.aws_s3_bucket: str = os.getenv("AWS_S3_BUCKET", "")
        self.aws_sqs_queue_url: str = os.getenv("AWS_SQS_QUEUE_URL", "")
        self.aws_sns_topic_arn: str = os.getenv("AWS_SNS_TOPIC_ARN", "")
        self.aws_cognito_user_pool_id: str = os.getenv("AWS_COGNITO_USER_POOL_ID", "")
        self.aws_cognito_client_id: str = os.getenv("AWS_COGNITO_CLIENT_ID", "")
        self.aws_dynamodb_table: str = os.getenv("AWS_DYNAMODB_TABLE", "")
        self.aws_cloudwatch_log_group: str = os.getenv("AWS_CLOUDWATCH_LOG_GROUP", "")

        # Initial default administrator (loaded from env; never hardcoded)
        self.default_admin_username: str = os.getenv("DEFAULT_ADMIN_USERNAME", "").strip()
        self.default_admin_password: str = os.getenv("DEFAULT_ADMIN_PASSWORD", "")

        if self.app_mode == "production":
            if self.app_secret_key == "dev-only-shaadishield-secret-change-in-production" or len(self.app_secret_key) < 16:
                raise RuntimeError(
                    "APP_SECRET_KEY must be set to a strong secret (>=16 chars) in production mode."
                )
            raw_db_env = os.getenv("DATABASE_URL", "").strip()
            if not raw_db_env or raw_db_env.startswith("sqlite"):
                raise RuntimeError(
                    "DATABASE_URL must be set to a PostgreSQL database (e.g. Neon) in production mode; SQLite is not permitted."
                )
            if not os.getenv("CORS_ORIGINS", "").strip():
                raise RuntimeError("CORS_ORIGINS must be configured in production mode.")
            if not os.getenv("PUBLIC_FRONTEND_URL", "").strip():
                raise RuntimeError("PUBLIC_FRONTEND_URL must be configured in production mode.")


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
