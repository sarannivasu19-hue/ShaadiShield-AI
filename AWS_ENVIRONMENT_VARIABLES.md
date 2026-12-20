# ShaadiShield AI — AWS Production Environment Variables

## Backend (EC2 / Lambda / App Host)
| Variable | Example / Value | Notes |
|---|---|---|
| `APP_MODE` | `production` | Enforces strong `APP_SECRET_KEY`. |
| `APP_SECRET_KEY` | `<64-char-random-secret>` | Required in production. |
| `DATABASE_URL` | `postgresql+psycopg://user:pass@rds-endpoint:5432/shaadishield` | Amazon RDS PostgreSQL Free Tier. |
| `CORS_ORIGINS` | `https://main.<app-id>.amplifyapp.com` | Amplify HTTPS origin. |
| `PUBLIC_FRONTEND_URL` | `https://main.<app-id>.amplifyapp.com` | Used in generated QR URLs. |
| `STORAGE_PROVIDER` | `s3` | Uses `S3StorageService` with presigned URLs. |
| `AWS_REGION` | `ap-south-1` | Target AWS region. |
| `AWS_S3_BUCKET` | `shaadishield-media-<unique>` | Private S3 bucket. |
| `AWS_CLOUDWATCH_LOG_GROUP` | `/aws/shaadishield/backend` | Optional CloudWatch logging. |

## Frontend (AWS Amplify Hosting)
| Variable | Example / Value |
|---|---|
| `VITE_API_BASE_URL` | `https://api.<your-domain>` |
