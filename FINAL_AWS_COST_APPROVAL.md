# ShaadiShield AI — Final AWS Cost & Eligibility Verification

> **Status:** `AWAITING EXPLICIT USER APPROVAL` — No AWS account upgrade performed, no UPI AutoPay enabled, and **zero AWS resources created**.

---

## 1. AWS Account Plan Context (Important)
AWS accounts created under the newer **AWS Free Account Plan** (credit-based, up to 6 months or until credits expire) restrict certain paid/production services and never bill automatically without upgrading to a **Paid Account Plan**. Legacy **12-Month Free Tier** allowances (EC2, RDS, S3) only apply to eligible new accounts within their first 12 months, whereas **Always Free** allowances (Lambda, CloudWatch basic limits, Amplify Free Hosting tier) do not expire after 12 months.

Because we do **not** have live AWS CLI credentials configured on this machine to query your exact account plan or remaining promotional credits, **credit coverage cannot be assumed** and must be verified in your AWS Billing & Cost Management console before provisioning.

---

## 2. Service-by-Service Cost & Eligibility Audit

| # | Service | Free Plan / Always Free Eligibility | Promotional Credit Coverage | Expected Monthly Cost (Within Free Limits) | Potential Additional Charges | Account Upgrade Required? | Payment Verification Required? |
|---|---|---|---|---|---|---|---|
| 1 | **AWS Amplify Hosting** | Always Free hosting tier (5 GB storage, 100 GB transfer, 1M reqs/mo) + 12-Mo build mins (100–1,000 build mins/mo) | Eligible if credits exist | **\$0.00** | \$0.15/GB data transfer or \$0.01/build min if exceeded (paid tier) | No for Free Hosting tier | Yes (AWS account signup requires payment verification) |
| 2 | **Amazon EC2 (`t2.micro` / `t3.micro`)** | 12-Month Free Tier only (**750 hrs/mo** pooled + 30 GB EBS). **Not Always Free.** | Eligible on Free Plan (up to credit cap) / Paid Plan | **\$0.00** (first 12 mos, 1 instance only) | ~\$8–10/mo after 12 months, >750 hrs, Elastic IP when detached, or >30 GB EBS | Possibly (Free Plan expires after 6 mos / credit depletion) | Yes |
| 3 | **Amazon RDS PostgreSQL (`db.t3.micro` Single-AZ)** | 12-Month Free Tier only (**750 hrs/mo** + 20 GB gp2 + 20 GB backups). **Not Always Free.** | Eligible (up to credit cap) | **\$0.00** (first 12 mos, Single-AZ only) | ~\$13–18/mo after 12 months; **high risk** if Multi-AZ, >20 GB, or >1 instance | Often restricted or requires Paid Plan beyond 6-mo Free Plan | Yes |
| 4 | **Amazon S3 (Standard)** | 12-Month Free Tier only (**5 GB** storage, 20k GET, 2k PUT/mo). **Not Always Free.** | Eligible | **\$0.00** (first 12 mos, < 5 GB) | \$0.023/GB-mo + request/egress fees after 12 mos or >5 GB | No | Yes |
| 5 | **AWS Lambda** | **Always Free** (**1M requests/mo** + **400,000 GB-seconds/mo**) | Eligible | **\$0.00** | \$0.20 per 1M requests + \$0.0000166667/GB-s beyond Always Free | No | Yes (at AWS account creation) |
| 6 | **Amazon CloudWatch** | **Always Free** (**5 GB** log ingestion/archive, 10 custom metrics, 10 alarms, 1M API reqs/mo) | Eligible | **\$0.00** | \$0.50/GB log ingestion & `GetMetricData` charges beyond free limits | No | Yes |

**Explicitly Excluded (Zero-Spend Protection):**
- **NAT Gateways** (~\$32+/month minimum — never provisioned)
- **Amazon SNS SMS** (per-SMS carrier charges — disabled)
- **Amazon Transcribe / Translate** (paid beyond trial — not used)

---

## 3. Safest Recommended Deployment Architecture (Preserving All Features)

To preserve **FastAPI**, **19 SQLAlchemy relational tables**, **real-time WebSockets (`/ws/events/{event_id}`)**, **voice/photo uploads**, and **WinterAdvisoryFunction** without breaking functionality or triggering NAT Gateway charges:

1. **Frontend (`frontend/`)**: **AWS Amplify Hosting** (`amplify.yml`) — HTTPS + SPA rewrite to `/index.html`, connected via `VITE_API_BASE_URL`.
2. **Backend (`backend/`)**: **Single Amazon EC2 (`t2.micro` / `t3.micro`)** in a public subnet with Security Group (`80/443` HTTPS via Caddy/Nginx reverse proxy to `uvicorn` on `8001`). *Why EC2 instead of Lambda+Mangum?* Keeps in-memory WebSockets (`/ws/events/{event_id}`) working natively with zero refactoring and zero NAT Gateway cost.
3. **Database**:
   - **Recommended on AWS (within 12-Month Free Tier)**: **Amazon RDS PostgreSQL (`db.t3.micro` Single-AZ, 20 GB gp2)** connected via `DATABASE_URL`.
   - **Ultra-Safe Zero-Cost Alternative (No 12-Month Expiry Risk)**: Keep PostgreSQL on an existing free-forever managed PostgreSQL tier or local EBS volume on the single EC2 instance (with automated `pg_dump` backups to S3) if your 12-month RDS Free Tier has expired.
4. **Media Storage**: **Amazon S3** private bucket (`STORAGE_PROVIDER=s3`, Block All Public Access ON, presigned URLs via `S3StorageService`).
5. **Serverless Winter Advisory**: **AWS Lambda (`WinterAdvisoryFunction`)** via `aws-sam/template.yaml` (Always Free tier).
6. **Observability**: **Amazon CloudWatch Logs** (5 GB/mo Always Free, strict 7-day retention to avoid storage growth) + **AWS Budgets \$0.01 Zero-Spend Alert** before provisioning anything.

---

## 4. Required Pre-Approval Checklist
Before Stage F (provisioning) can begin, please confirm:
1. You have checked your **AWS Billing Console -> Free Tier / Credits** to confirm whether your account is on the 6-month Free Account Plan or Paid Plan with active 12-month Free Tier/credits.
2. You approve creating the resources listed in Section 3 (Amplify, 1× EC2 `t2.micro`/`t3.micro`, 1× RDS `db.t3.micro` Single-AZ or local PostgreSQL, 1× private S3 bucket, 1× `WinterAdvisoryFunction` Lambda, CloudWatch Logs).
3. You have configured `aws` CLI and `sam` CLI locally with an IAM user (never root) and set a **\$1.00 AWS Budget alert**.
