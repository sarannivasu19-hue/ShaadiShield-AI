# AWS Integration & Free-First Setup Guide

ShaadiShield AI follows a **Free-First AWS Architecture**: the entire application runs 100% locally with **zero AWS credentials, zero paid plans, and zero billable cloud resources**.

## 1. AWS SAM (`WinterAdvisoryFunction`)
Location: `aws-sam/`
- `aws-sam/template.yaml` — SAM template defining `WinterAdvisoryFunction` (`POST /winter-advisory`, Python 3.13, 128 MB).
- `aws-sam/winter_advisory/app.py` — `lambda_handler` + `evaluate_winter_advisory` evaluating temperature, precipitation, and wind to produce structured winter safety advisories.
- `aws-sam/events/winter_cold_event.json` — Sample SAM event payload.
- `aws-sam/tests/test_winter_advisory.py` — Automated unit tests.

### Local SAM CLI Invocation (if AWS SAM CLI is installed)
```powershell
cd aws-sam
sam build
sam local invoke WinterAdvisoryFunction -e events/winter_cold_event.json
```
> **Note:** On this development machine, `sam` CLI is not installed in `PATH`; therefore, local execution is demonstrated and tested by directly invoking `lambda_handler` in Python (`aws-sam/tests/test_winter_advisory.py`) and via `LambdaAdvisoryService` in `backend/app/services/adapters.py`. Local SAM execution is **not** a cloud deployment.

## 2. Optional Cloud Adapters (`backend/app/services/adapters.py`)
- `LambdaAdvisoryService`: Runs `aws-sam/winter_advisory/app.py` locally (`execution_mode: "aws_sam_local_handler"`).
- `S3StorageService`: Saves media to `uploads/` locally; supports S3 when `STORAGE_PROVIDER=s3` and `AWS_S3_BUCKET` are set.
- `CognitoAuthAdapter`: Local PBKDF2 + JWT active by default; Cognito configuration optional via env vars.
- `DynamoDBAdapter`: Local SQLite/PostgreSQL SQLAlchemy active by default.
- `QueueService` & `NotificationService`: Immediate local dispatch + WebSockets active by default; optional SQS/SNS via env vars.

No Amazon Transcribe, Amazon Translate, or paid third-party APIs are used.
