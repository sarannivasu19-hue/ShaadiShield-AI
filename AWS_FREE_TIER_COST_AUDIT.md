# ShaadiShield AI — AWS Free Tier & Cost Audit (Phase 5)

> **Strict Cost Protection**: No AWS account upgrade, no UPI AutoPay, no NAT Gateways, and no resources created without explicit user approval.

| # | Service | Why Required | Pricing Model | Free Plan / 12-Mo Free Tier | Credit Eligibility | Usage Limits | Potential Unexpected Charges | Account Upgrade / Payment Required? |
|---|---|---|---|---|---|---|---|---|
| 1 | **AWS Amplify Hosting** | Host React + Vite SPA over HTTPS | Pay-as-you-go per build min, GB stored, GB served | 12-Mo Free Tier: 1,000 build mins/mo, 5 GB storage, 15 GB served/mo | Yes (if promotional credits exist) | 15 GB/mo bandwidth | Bandwidth over 15 GB/mo (\$0.15/GB) | AWS account with valid payment verification required |
| 2 | **AWS Lambda** | Run `WinterAdvisoryFunction` + optional Mangum REST API | Per request + GB-second compute | **Always Free**: 1M requests/mo + 400,000 GB-s/mo | Yes | 1M reqs/mo | Exceeding 1M requests or high memory/duration | Standard AWS account |
| 3 | **Amazon API Gateway (HTTP + WebSocket)** | Expose Lambda REST & WebSocket endpoints | Per million API calls / messages + connection mins | 12-Mo Free Tier: 1M HTTP/REST calls + 1M WS messages/mo | Yes | 1M calls/mo | **Post-12-month** per-million request charges | Standard AWS account |
| 4 | **Amazon RDS (PostgreSQL)** | Persistent relational DB for SQLAlchemy | Per instance-hour + GB storage | 12-Mo Free Tier: 750 hrs/mo `db.t3.micro`/`db.t4g.micro` Single-AZ + 20 GB gp2 | Yes | 1 Single-AZ instance, 20 GB | **High risk if Multi-AZ, >20 GB, or >750 hrs/mo across instances** | Payment verification required; **must not exceed 1 micro instance** |
| 5 | **Amazon S3** | Private storage for voice & photos | Per GB stored + PUT/GET requests | 12-Mo Free Tier: 5 GB Standard, 20k GET, 2k PUT/mo | Yes | 5 GB | Data transfer out (>100 GB) or >5 GB storage | Standard AWS account |
| 6 | **Amazon DynamoDB** | Optional WS connection table / adapter | On-demand or Provisioned WCU/RCU + GB | **Always Free**: 25 GB, 25 WCU, 25 RCU | Yes | 25 WCU/RCU | On-demand bursts or Global Tables | Standard AWS account |
| 7 | **Amazon CloudWatch** | Lambda & app logs | Per GB ingested + stored | **Always Free**: 5 GB log ingestion, 10 custom metrics | Yes | 5 GB/mo | Verbose debug logging >5 GB | Standard AWS account |
| 8 | **Amazon Cognito** | Optional managed auth | Per MAU | **Always Free**: 10,000 MAUs (Lite/Essentials) | Yes | 10k MAUs | SMS MFA / Advanced Security | Not required (local JWT active) |
| 9 | **Amazon SNS / SQS** | Optional async queue & pub/sub | Per million requests | **Always Free**: 1M SQS reqs + 1M SNS publishes | Yes | 1M/mo | **SMS via SNS is NEVER free** | SMS disabled by design |
| 10 | **NAT Gateway** | **NOT USED** | \$0.045/hr + \$0.045/GB | **NONE (Always Paid)** | Limited | N/A | **~\$32+/month minimum** | **Strictly excluded** |
