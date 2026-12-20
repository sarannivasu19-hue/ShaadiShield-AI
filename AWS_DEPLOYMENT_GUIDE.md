# ShaadiShield AI — AWS Deployment Guide (Stage B Prepared)

> **Status**: `AWS CONFIGURATION PREPARED` (no AWS resources created; awaiting explicit user approval).

## 1. Prerequisites (Not Yet Installed on This Host)
1. Install **AWS CLI v2** and run `aws configure` (IAM user with least-privilege permissions).
2. Install **AWS SAM CLI** (`sam --version`).
3. Confirm AWS account Free Tier eligibility / promotional credits in AWS Billing Console.

## 2. Frontend Deployment (AWS Amplify Hosting)
- Config file: `amplify.yml` (`appRoot: frontend`, build output `dist`).
- Set environment variable in Amplify Console:
  - `VITE_API_BASE_URL=https://<your-backend-https-domain>`
- Add Amplify Rewrite rule:
  - Source: `</^[^.]+$|\.(?!(css|gif|ico|jpg|js|png|txt|svg|woff|ttf|map|json)$)([^.]+$)/>` -> Target: `/index.html` (`200`).

## 3. Backend & Database Deployment
- **Option A (Full Feature Parity incl. In-Memory WebSockets)**:
  - Deploy `backend/` (`uvicorn app.main:app --host 0.0.0.0 --port 8001`) on EC2 `t2.micro`/`t3.micro` (12-Month Free Tier) behind HTTPS (Caddy/Nginx/ALB).
  - Connect to **Amazon RDS PostgreSQL** (`db.t3.micro` Single-AZ, 20 GB gp2, 12-Month Free Tier) via `DATABASE_URL`.
- **Option B (Serverless REST via Mangum)**:
  - Entrypoint: `backend/app/lambda_handler.py` (`handler = Mangum(app, lifespan="on")`), dependencies in `backend/requirements-aws.txt`.
  - Note: Stateful WebSockets (`/ws/events/{event_id}`) require adding API Gateway WebSocket API + DynamoDB connection table.

## 4. Private Media Storage (Amazon S3)
- Create private S3 bucket (Block All Public Access enabled).
- Set `STORAGE_PROVIDER=s3` and `AWS_S3_BUCKET=<bucket-name>`.

## 5. Serverless Winter Advisory (`aws-sam/`)
```powershell
cd aws-sam
sam validate
sam build
sam deploy --guided
```
