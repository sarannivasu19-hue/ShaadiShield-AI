# ShaadiShield AI — AWS Architecture

## 1. Modular Provider Architecture
ShaadiShield AI uses a clean adapter layer in `backend/app/services/adapters.py` so every capability runs 100% locally in `APP_MODE=local_demo` and can optionally switch to AWS services via environment variables without changing business logic:

| Capability | Local Default | Optional AWS Adapter |
|---|---|---|
| Identity & Auth | PBKDF2-HMAC-SHA256 + HS256 JWT (`security.py`) | `CognitoAuthAdapter` (Amazon Cognito User Pools) |
| Primary Database | SQLite (`shaadishield.db`) / PostgreSQL | `DynamoDBAdapter` (PK/SK CRUD store) |
| Media Storage | Local `uploads/` + `FileResponse` | `S3StorageService` (Private S3 + Presigned URLs) |
| Serverless Processing | Local Python SAM Handler Invocation | 5 AWS Lambda Functions (`aws-sam/template.yaml`) |
| Queuing & Pub/Sub | Local immediate dispatch + WebSockets | `QueueService` (SQS) & `NotificationService` (SNS) |
| Observability | Python structured logging + `audit_logs` | `CloudWatchLogger` (JSON logs, zero PII/secrets) |

## 2. AWS SAM Serverless Functions (`aws-sam/`)
1. `GuestRegistrationFunction` — Validates QR guest registration payloads.
2. `SeatAllocationFunction` — Computes consecutive seat allocations per table.
3. `WinterAdvisoryFunction` — Evaluates winter weather conditions & safety advisories.
4. `AnnouncementProcessorFunction` — Renders personalized announcement batches.
5. `ThankYouMessageProcessorFunction` — Renders Beyond the Celebration thank-you batches.

## 3. Least-Privilege IAM Design
- Each Lambda function uses a scoped execution role limited to its own CloudWatch Log Group and specific target resource (no `*` AdministratorAccess).
- No AWS credentials are ever embedded in `frontend/` or committed to Git.
