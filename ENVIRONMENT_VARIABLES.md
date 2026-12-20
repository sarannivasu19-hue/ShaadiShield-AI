# ShaadiShield AI — Environment Variables

## Backend (`backend/.env` or Render Web Service Env)
| Variable | Default (Local) | Production / Notes |
|---|---|---|
| `APP_MODE` | `local_demo` | Set `production` in production (enforces non-default `APP_SECRET_KEY`). |
| `APP_SECRET_KEY` | `dev-only-shaadishield-secret-change-in-production` | **Required in production**: 64-char random secret. |
| `DATABASE_URL` | `sqlite:///.../backend/shaadishield.db` | Set to PostgreSQL URI (`postgresql+psycopg://...`) in production. |
| `CORS_ORIGINS` | `http://localhost:5174,...` | Comma-separated allowed frontend origins. |
| `PUBLIC_FRONTEND_URL` | `http://localhost:5174` | Public frontend URL used inside generated QR registration links. |
| `UPLOAD_DIR` | `../uploads` | Persistent disk path for uploaded audio & photos. |
| `WEATHER_API_BASE_URL` | `https://api.open-meteo.com/v1/forecast` | Free Open-Meteo endpoint. |
| `STORAGE_PROVIDER` | `local` | `local` or `s3`. |
| `AWS_REGION` | `ap-south-1` | AWS region (only used when AWS providers are enabled). |
| `AWS_S3_BUCKET` | `""` | Optional private S3 bucket name. |
| `AWS_DYNAMODB_TABLE` | `""` | Optional DynamoDB table name. |
| `AWS_SQS_QUEUE_URL` | `""` | Optional SQS queue URL. |
| `AWS_SNS_TOPIC_ARN` | `""` | Optional SNS topic ARN (SMS disabled). |
| `AWS_COGNITO_USER_POOL_ID` / `AWS_COGNITO_CLIENT_ID` | `""` | Optional Cognito User Pool config. |
| `AWS_CLOUDWATCH_LOG_GROUP` | `""` | Optional CloudWatch log group. |

## Frontend (`frontend/.env` or Render Static Site Env)
| Variable | Default (Local) | Production / Notes |
|---|---|---|
| `VITE_API_BASE_URL` | `""` (uses Vite `/api` and `/ws` proxy) | Set to deployed backend origin, e.g. `https://shaadishield-backend.onrender.com`. |
