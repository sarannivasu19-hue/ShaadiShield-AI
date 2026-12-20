# AWS Cost & Free Tier Analysis

> **Core Principle:** ShaadiShield AI runs **100% locally at \$0.00 cost** with zero AWS credentials required. No paid AWS services or cloud resources are created automatically.

| AWS Service | Free Allowance / Eligibility | Potential Charges / Risks | Local Free Alternative (Active by Default) |
|---|---|---|---|
| **AWS Lambda** | Always Free: 1M requests/month & 400,000 GB-seconds compute/month | Exceeding 1M requests or high memory/duration | Local Python SAM handlers (`aws-sam/`) |
| **Amazon Cognito** | Always Free: up to 10,000 MAUs (Essentials/Lite) | Advanced security features, SMS MFA | Local PBKDF2 + JWT (`security.py`) |
| **Amazon DynamoDB** | Always Free: 25 GB storage, 25 WCU/RCU | On-demand spikes, Global Tables, backups | Local SQLite / PostgreSQL + `DynamoDBAdapter` local store |
| **Amazon S3** | 12-Month Free Tier: 5 GB Standard, 20k GET, 2k PUT | Storage >5 GB, data transfer out | Local `uploads/` directory (`S3StorageService`) |
| **Amazon SQS** | Always Free: 1M requests/month | Exceeding 1M requests/month | Local immediate dispatch (`QueueService`) |
| **Amazon SNS** | Always Free: 1M publishes/month (HTTP/SQS) | **SMS delivery is NOT free** (per-SMS carrier charges) | In-app WebSockets (`ws_manager`); SMS disabled |
| **Amazon CloudWatch** | Always Free: 5 GB log ingestion & 10 custom metrics | High-volume logs or retention > free tier | Local `CloudWatchLogger` + `audit_logs` table |
| **API Gateway** | 12-Month Free Tier: 1M HTTP/REST calls/month | Post-12-month per-million request fees | FastAPI REST + WebSockets (`uvicorn`) |
| **Amazon Transcribe / Translate** | Limited 12-month trial only; paid per minute/character | **Costly beyond trial** | **Not used** — manual transcripts & demo translations |

## Cost Protection Rules
1. Never activate paid plans or deploy cloud stacks without explicit user approval.
2. Never enable SMS via SNS.
3. Keep `APP_MODE=local_demo` as the default.
