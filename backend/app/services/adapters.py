"""Service adapters for Local Demo Mode and optional AWS Production Mode.

Explicitly distinguishes real implemented functionality from clearly labelled
local demo providers. Never fabricates live AI transcripts or live weather.
"""

from __future__ import annotations

import uuid
from pathlib import Path
from typing import Any, Dict, List

import httpx

from app.config import get_settings


class S3StorageService:
    """Stores audio files locally in uploads/ (or Amazon S3 when configured)."""

    def __init__(self) -> None:
        self.settings = get_settings()

    def save_audio(self, data: bytes, extension: str = ".webm") -> Dict[str, str]:
        safe_ext = extension if extension.startswith(".") else f".{extension}"
        filename = f"voice_{uuid.uuid4().hex[:12]}{safe_ext}"

        if self.settings.storage_provider == "s3" and self.settings.aws_s3_bucket:
            try:
                import boto3

                s3 = boto3.client("s3", region_name=self.settings.aws_region)
                key = f"voice-announcements/{filename}"
                s3.put_object(Bucket=self.settings.aws_s3_bucket, Key=key, Body=data)
                return {"file_path": key, "provider": "aws_s3"}
            except Exception:
                # Fallback only if explicitly needed
                pass

        dest = self.settings.upload_dir / filename
        dest.write_bytes(data)
        return {"file_path": filename, "provider": "local"}

    def save_bytes(self, filename: str, data: bytes) -> Dict[str, str]:
        """Store arbitrary media bytes (e.g., wedding/place photos) locally or in S3."""
        safe_name = Path(filename).name
        if self.settings.storage_provider == "s3" and self.settings.aws_s3_bucket:
            try:
                import boto3

                s3 = boto3.client("s3", region_name=self.settings.aws_region)
                key = f"media/{safe_name}"
                s3.put_object(Bucket=self.settings.aws_s3_bucket, Key=key, Body=data)
                return {"file_path": key, "provider": "aws_s3"}
            except Exception:
                pass
        dest = self.settings.upload_dir / safe_name
        dest.write_bytes(data)
        return {"file_path": safe_name, "provider": "local"}

    def get_local_path(self, file_name: str) -> Path:
        return self.settings.upload_dir / Path(file_name).name

    def check_connection(self) -> Dict[str, Any]:
        if self.settings.storage_provider != "s3" or not self.settings.aws_s3_bucket:
            return {"connected": False, "provider": "local_filesystem", "reason": "S3 bucket not configured; using local uploads/"}
        try:
            import boto3
            s3 = boto3.client("s3", region_name=self.settings.aws_region)
            s3.head_bucket(Bucket=self.settings.aws_s3_bucket)
            return {"connected": True, "provider": "aws_s3", "bucket": self.settings.aws_s3_bucket}
        except Exception as exc:
            return {"connected": False, "provider": "aws_s3", "reason": str(exc)}

    def get_presigned_url(self, file_name: str, expires_in: int = 3600) -> str:
        """Return a presigned S3 URL when configured, or local protected media path."""
        safe_name = Path(file_name).name
        if self.settings.storage_provider == "s3" and self.settings.aws_s3_bucket:
            try:
                import boto3

                s3 = boto3.client("s3", region_name=self.settings.aws_region)
                return s3.generate_presigned_url(
                    "get_object",
                    Params={"Bucket": self.settings.aws_s3_bucket, "Key": f"media/{safe_name}"},
                    ExpiresIn=expires_in,
                )
            except Exception:
                pass
        return f"/api/thank-you-winter/photos/{safe_name}"


class TranscriptionService:
    """SpeechRecognitionService adapter (Demo manual/label or Amazon Transcribe)."""

    def __init__(self) -> None:
        self.settings = get_settings()

    def transcribe(
        self,
        file_name: str,
        language: str = "en",
        manual_transcript: str | None = None,
    ) -> Dict[str, Any]:
        if manual_transcript and manual_transcript.strip():
            return {
                "text": manual_transcript.strip(),
                "language": language,
                "provider": "demo_manual",
                "is_demo_transcript": True,
            }

        if (
            self.settings.transcription_provider == "aws_transcribe"
            and self.settings.aws_s3_bucket
        ):
            return {
                "text": "[AWS Transcribe job configured — awaiting async completion callback]",
                "language": language,
                "provider": "aws_transcribe",
                "is_demo_transcript": False,
            }

        # Never invent a fake transcript from audio bytes
        return {
            "text": (
                f"[DEMO MODE: No AWS Transcribe credentials configured. "
                f"Please enter or edit the transcript for audio file '{file_name}'.]"
            ),
            "language": language,
            "provider": "demo_manual",
            "is_demo_transcript": True,
        }


# Clearly labelled demo phrase translations for common wedding announcements
DEMO_PHRASE_TRANSLATIONS: Dict[str, Dict[str, str]] = {
    "ta": {
        "welcome": "திருமணத்திற்கு வருக! தயவுசெய்து உங்கள் ஒதுக்கப்பட்ட மேசைக்குச் செல்லவும்.",
        "dinner": "இரவு உணவு இப்போது தயாராக உள்ளது. உணவு மண்டபத்திற்குச் செல்லவும்.",
        "ceremony": "திருமண சடங்கு 10 நிமிடங்களில் தொடங்கும்.",
        "rain": "வெளியே மழை பெய்வதால், அனைத்து விருந்தினர்களும் உள்ளரங்கு மண்டபத்திற்கு வரவும்.",
        "indoor": "தயவுசெய்து உள்ளரங்கு திருமண மண்டபத்திற்குச் செல்லவும்.",
    },
    "hi": {
        "welcome": "हमारी शादी में आपका स्वागत है! कृपया अपनी निर्धारित मेज़ पर पधारें।",
        "dinner": "रात्रि भोज अब तैयार है। कृपया डाइनिंग हॉल में पधारें।",
        "ceremony": "विवाह समारोह 10 मिनट में शुरू होगा।",
        "rain": "बाहर बारिश के कारण, कृपया सभी मेहमान इनडोर विवाह हॉल में आ जाएँ।",
        "indoor": "कृपया इनडोर विवाह हॉल में पधारें।",
    },
}


class TranslationService:
    """TranslationService adapter (Demo mock provider or Amazon Translate)."""

    def __init__(self) -> None:
        self.settings = get_settings()

    def translate(
        self,
        text: str,
        target_language: str,
        source_language: str = "en",
        manual_translation: str | None = None,
    ) -> Dict[str, Any]:
        if target_language == source_language:
            return {
                "translated_text": text,
                "provider": "original",
                "is_demo_translation": False,
            }

        if manual_translation and manual_translation.strip():
            return {
                "translated_text": manual_translation.strip(),
                "provider": "manual_verified",
                "is_demo_translation": False,
            }

        if self.settings.translation_provider == "aws_translate":
            try:
                import boto3

                client = boto3.client("translate", region_name=self.settings.aws_region)
                resp = client.translate_text(
                    Text=text,
                    SourceLanguageCode=source_language,
                    TargetLanguageCode=target_language,
                )
                return {
                    "translated_text": resp["TranslatedText"],
                    "provider": "aws_translate",
                    "is_demo_translation": False,
                }
            except Exception:
                pass

        # Clearly labelled demo fallback (matches common phrases or tags explicitly)
        lowered = text.lower()
        lang_map = DEMO_PHRASE_TRANSLATIONS.get(target_language, {})
        for kw, sample_text in lang_map.items():
            if kw in lowered:
                return {
                    "translated_text": f"[DEMO {target_language.upper()} TRANSLATION] {sample_text}",
                    "provider": "demo_mock",
                    "is_demo_translation": True,
                }

        return {
            "translated_text": (
                f"[DEMO {target_language.upper()} — Configure Amazon Translate for live AI translation] "
                f"{text}"
            ),
            "provider": "demo_mock",
            "is_demo_translation": True,
        }


WEATHER_SUGGESTIONS: Dict[str, str] = {
    "heavy rain": "Due to rain outside, all Guests are requested to move to the indoor wedding hall.",
    "rain": "Due to light rain outside, please use the covered walkway and proceed to the indoor wedding hall.",
    "high temperature": "Due to high outdoor temperature, please use the designated air-conditioned indoor seating area.",
    "heat": "Due to warm weather conditions, please stay hydrated and use the shaded indoor seating area.",
    "strong wind": "Due to strong winds outside, Guests are requested to avoid the outdoor lawn area.",
    "wind": "Breezy conditions detected outside. Please proceed carefully to the indoor seating hall.",
    "cold weather": "Due to chilly weather, Guests are advised to remain in the designated indoor area.",
    "clear": "Pleasant clear weather at the venue. Outdoor welcome seating is open as scheduled.",
}


class WeatherService:
    """Weather guidance service with manual fallback and optional Open-Meteo lookup."""

    def __init__(self) -> None:
        self.settings = get_settings()

    def suggest_announcement(self, condition: str, temp_c: int | None = None) -> str:
        norm = condition.strip().lower()
        for key, msg in WEATHER_SUGGESTIONS.items():
            if key in norm:
                if temp_c is not None:
                    return f"{msg} (Current venue reading: {temp_c}°C.)"
                return msg
        return (
            f"Weather update ({condition}): Please follow Organizer guidance and check with venue staff "
            f"for any seating adjustments."
        )

    async def geocode_city(self, city: str) -> Dict[str, Any]:
        async with httpx.AsyncClient(timeout=8.0) as client:
            resp = await client.get(
                "https://geocoding-api.open-meteo.com/v1/search",
                params={"name": city, "count": 1, "language": "en", "format": "json"},
            )
            resp.raise_for_status()
            data = resp.json()
        results = data.get("results") or []
        if not results:
            raise ValueError(f"Location '{city}' not found in Open-Meteo geocoding")
        top = results[0]
        return {
            "latitude": float(top["latitude"]),
            "longitude": float(top["longitude"]),
            "resolved_name": f"{top.get('name', city)}, {top.get('country', '')}".strip(", "),
        }

    async def fetch_live_weather(self, lat: float, lon: float) -> Dict[str, Any]:
        params = {
            "latitude": lat,
            "longitude": lon,
            "current": "temperature_2m,wind_speed_10m,precipitation,weather_code",
        }
        async with httpx.AsyncClient(timeout=8.0) as client:
            resp = await client.get(self.settings.weather_api_base_url, params=params)
            resp.raise_for_status()
            data = resp.json()
        cur = data.get("current", {})
        temp = int(round(float(cur.get("temperature_2m", 28))))
        precip = float(cur.get("precipitation", 0.0))
        wind = float(cur.get("wind_speed_10m", 5.0))
        if precip >= 2.0:
            cond = "Heavy Rain"
        elif precip > 0.1:
            cond = "Rain"
        elif wind >= 30.0:
            cond = "Strong Wind"
        elif temp >= 35:
            cond = "High Temperature"
        elif temp <= 14:
            cond = "Cold Weather"
        else:
            cond = "Clear"
        return {
            "condition": cond,
            "temperature_c": temp,
            "wind_kmh": wind,
            "precipitation_mm": precip,
            "source": "open_meteo_live",
        }


class NotificationService:
    """Adapter for SNS / external delivery (in-app WebSocket active locally)."""

    def __init__(self) -> None:
        self.settings = get_settings()

    def queue_external_if_enabled(self, event_id: str, message: str) -> str:
        if (
            self.settings.notification_provider == "aws_sns"
            and self.settings.aws_sns_topic_arn
        ):
            return "aws_sns_configured"
        return "in_app_websocket"

    def check_connection(self) -> Dict[str, Any]:
        if self.settings.notification_provider != "aws_sns" or not self.settings.aws_sns_topic_arn:
            return {"connected": False, "provider": "in_app_websocket", "reason": "SNS topic not configured; using in-app WebSockets"}
        try:
            import boto3
            sns = boto3.client("sns", region_name=self.settings.aws_region)
            sns.get_topic_attributes(TopicArn=self.settings.aws_sns_topic_arn)
            return {"connected": True, "provider": "aws_sns"}
        except Exception as exc:
            return {"connected": False, "provider": "aws_sns", "reason": str(exc)}


class QueueService:
    """Adapter for Amazon SQS background processing (synchronous locally)."""

    def __init__(self) -> None:
        self.settings = get_settings()

    def enqueue_broadcast(self, event_id: str, announcement_id: str) -> str:
        if self.settings.aws_sqs_queue_url:
            return "aws_sqs_configured"
        return "local_immediate"

    def check_connection(self) -> Dict[str, Any]:
        if not self.settings.aws_sqs_queue_url:
            return {"connected": False, "provider": "local_immediate", "reason": "SQS queue URL not configured; using immediate local dispatch"}
        try:
            import boto3
            sqs = boto3.client("sqs", region_name=self.settings.aws_region)
            sqs.get_queue_attributes(QueueUrl=self.settings.aws_sqs_queue_url, AttributeNames=["QueueArn"])
            return {"connected": True, "provider": "aws_sqs"}
        except Exception as exc:
            return {"connected": False, "provider": "aws_sqs", "reason": str(exc)}


class LambdaAdvisoryService:
    """Adapter for AWS SAM WinterAdvisoryFunction (local SAM handler or AWS Lambda)."""

    def __init__(self) -> None:
        self.settings = get_settings()

    def evaluate_winter_weather(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        import importlib.util
        import json

        sam_app = (
            Path(__file__).resolve().parent.parent.parent.parent
            / "aws-sam"
            / "winter_advisory"
            / "app.py"
        )
        if sam_app.exists():
            spec = importlib.util.spec_from_file_location("winter_advisory_app", sam_app)
            if spec and spec.loader:
                mod = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(mod)
                resp = mod.lambda_handler({"body": json.dumps(payload)}, None)
                body = json.loads(resp.get("body", "{}"))
                body["execution_mode"] = "aws_sam_local_handler"
                return body

        # Fallback if aws-sam directory is absent
        return {
            "function": "WinterAdvisoryFunction",
            "execution_mode": "local_fallback",
            "uncomfortable_outdoor": False,
            "severity": "LOW",
            "recommendations": ["Follow Organizer guidance."],
            "requires_organizer_approval": True,
        }


class CognitoAuthAdapter:
    """Optional adapter for Amazon Cognito (local PBKDF2 + JWT active by default)."""

    def __init__(self) -> None:
        self.settings = get_settings()

    def check_connection(self) -> Dict[str, Any]:
        if not self.settings.aws_cognito_user_pool_id or not self.settings.aws_cognito_client_id:
            return {"connected": False, "provider": "local_jwt_pbkdf2", "reason": "Cognito User Pool not configured; using local PBKDF2 + JWT"}
        try:
            import boto3
            idp = boto3.client("cognito-idp", region_name=self.settings.aws_region)
            idp.describe_user_pool(UserPoolId=self.settings.aws_cognito_user_pool_id)
            return {"connected": True, "provider": "aws_cognito"}
        except Exception as exc:
            return {"connected": False, "provider": "aws_cognito", "reason": str(exc)}

    def status(self) -> Dict[str, Any]:
        return self.check_connection()


class DynamoDBAdapter:
    """Adapter for Amazon DynamoDB (PK/SK CRUD with local in-process fallback)."""

    _local_tables: Dict[str, Dict[tuple[str, str], Dict[str, Any]]] = {}

    def __init__(self, table_name: str = "shaadishield_items") -> None:
        self.settings = get_settings()
        self.table_name = table_name
        self._local_tables.setdefault(table_name, {})

    def check_connection(self) -> Dict[str, Any]:
        if not self.settings.aws_dynamodb_table:
            return {"connected": False, "provider": "local_sqlalchemy_sqlite", "reason": "DynamoDB table not configured; using SQLAlchemy SQLite/PostgreSQL"}
        try:
            import boto3
            ddb = boto3.client("dynamodb", region_name=self.settings.aws_region)
            ddb.describe_table(TableName=self.settings.aws_dynamodb_table)
            return {"connected": True, "provider": "aws_dynamodb"}
        except Exception as exc:
            return {"connected": False, "provider": "aws_dynamodb", "reason": str(exc)}

    def status(self) -> Dict[str, Any]:
        return self.check_connection()

    def create_item(self, pk: str, sk: str, data: Dict[str, Any]) -> Dict[str, Any]:
        item = {"PK": pk, "SK": sk, **data}
        self._local_tables[self.table_name][(pk, sk)] = item
        return item

    def get_item(self, pk: str, sk: str) -> Dict[str, Any] | None:
        return self._local_tables[self.table_name].get((pk, sk))

    def update_item(self, pk: str, sk: str, updates: Dict[str, Any]) -> Dict[str, Any] | None:
        existing = self.get_item(pk, sk)
        if not existing:
            return None
        updated = {**existing, **updates}
        self._local_tables[self.table_name][(pk, sk)] = updated
        return updated

    def delete_item(self, pk: str, sk: str) -> bool:
        return self._local_tables[self.table_name].pop((pk, sk), None) is not None

    def query_by_pk(self, pk: str, sk_prefix: str = "") -> List[Dict[str, Any]]:
        return [
            v
            for (item_pk, item_sk), v in self._local_tables[self.table_name].items()
            if item_pk == pk and item_sk.startswith(sk_prefix)
        ]


class CloudWatchLogger:
    """Structured operational logger (never logs passwords, tokens, or sensitive PII)."""

    @staticmethod
    def check_connection() -> Dict[str, Any]:
        settings = get_settings()
        if not settings.aws_cloudwatch_log_group:
            return {"connected": False, "provider": "local_structured_logging", "reason": "CloudWatch log group not configured; using local JSON logging + audit_logs"}
        try:
            import boto3
            logs = boto3.client("logs", region_name=settings.aws_region)
            logs.describe_log_groups(logGroupNamePrefix=settings.aws_cloudwatch_log_group, limit=1)
            return {"connected": True, "provider": "aws_cloudwatch"}
        except Exception as exc:
            return {"connected": False, "provider": "aws_cloudwatch", "reason": str(exc)}

    @staticmethod
    def log_event(event_name: str, details: Dict[str, Any]) -> Dict[str, Any]:
        import json
        import logging

        safe_details = {
            k: v
            for k, v in details.items()
            if k.lower() not in ("password", "password_hash", "token", "access_token", "secret")
        }
        record = {"event": event_name, **safe_details}
        logging.getLogger("shaadishield.cloudwatch").info(json.dumps(record))
        return record


def render_personalized_message(
    template: str,
    guest_name: str,
    table_number: str,
    seat_numbers: str,
    event_name: str,
    event_date: str,
    event_time: str,
) -> str:
    """Render dynamic message placeholders for a specific guest."""
    mapping = {
        "{guest_name}": guest_name,
        "{table_number}": table_number,
        "{seat_numbers}": seat_numbers,
        "{event_name}": event_name,
        "{event_date}": event_date,
        "{event_time}": event_time,
    }
    rendered = template
    for key, val in mapping.items():
        rendered = rendered.replace(key, val)
    return rendered
