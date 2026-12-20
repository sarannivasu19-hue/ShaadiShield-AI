# ShaadiShield AI — AWS Production Architecture Assessment (Stage A)

## 1. Frontend Architecture (AWS Amplify Hosting)
- **Target Service**: AWS Amplify Hosting (`amplify.yml` prepared).
- **Build**: `frontend/` -> `npm ci && npm run build` -> `frontend/dist`.
- **API & WebSocket Connectivity**: Configured via `VITE_API_BASE_URL` (`getApiUrl()` and `getWsUrl()` in `frontend/src/services/api.ts`).
- **SPA Routing**: Requires Amplify Rewrite rule `</^[^.]+$|\.(?!(css|gif|ico|jpg|js|png|txt|svg|woff|ttf|map|json)$)([^.]+$)/>` -> `/index.html` (`200`).

## 2. Backend Architecture (FastAPI + Mangum vs Persistent Compute)
- **REST Compatibility**: `backend/app/lambda_handler.py` wraps `app` with `Mangum(app, lifespan="on")`. All REST endpoints (`/api/auth/*`, `/api/events/*`, `/api/public/*`, `/api/guest/*`, `/api/admin/*`) are compatible with API Gateway HTTP API + Lambda.
- **WebSocket Constraint**: `backend/app/websocket/manager.py` uses an in-memory `EventConnectionManager`. **Lambda cannot maintain persistent WebSocket connections across stateless invocations.**
  - **Option A (Zero-Refactor Full Parity)**: Run FastAPI `uvicorn` on EC2 (`t2.micro`/`t3.micro` Free Tier) behind HTTPS (ALB/Cloudflare/Caddy).
  - **Option B (Pure Serverless)**: Use Lambda + API Gateway HTTP API for REST, plus API Gateway WebSocket API + DynamoDB connection table for `/ws/events/{event_id}`.

## 3. Database Architecture (SQLAlchemy Relational Models)
- **Assessment**: The application relies on 19 relational tables with foreign keys, `UNIQUE(event_id, mobile_number)`, `UNIQUE(seat_id)` seat-lock integrity, joins, and transactions (`seat_allocator.py`).
- **Recommendation**: **Do NOT migrate core tables to DynamoDB** (would break relational joins, unique seat constraints, and SQLAlchemy transactions). Use **Amazon RDS for PostgreSQL** (`db.t3.micro` / `db.t4g.micro`, 750 hrs/mo Free Tier for 12 months) with `DATABASE_URL=postgresql+psycopg://...`.

## 4. File Storage Architecture (Amazon S3)
- Voice recordings (`.wav`, `.webm`, etc.) and uploaded wedding/place photos are currently stored in `uploads/`.
- `S3StorageService` (`backend/app/services/adapters.py`) supports private S3 object upload and presigned URLs (`get_presigned_url`) when `STORAGE_PROVIDER=s3` and `AWS_S3_BUCKET` are configured.

## 5. Authentication
- Preserves existing PBKDF2-HMAC-SHA256 + HS256 JWT + DB-persisted `revoked_tokens` (works identically in production with strong `APP_SECRET_KEY`). Amazon Cognito remains optional (`CognitoAuthAdapter`).

## 6. Free-Tier Limitations & Account Access
- `aws` CLI and `sam` CLI are not installed on this host, and no AWS credentials are configured.
- No AWS resources have been provisioned.
