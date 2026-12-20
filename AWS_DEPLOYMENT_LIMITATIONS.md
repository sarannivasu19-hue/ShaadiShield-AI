# ShaadiShield AI — AWS Deployment Limitations

1. **AWS CLI & SAM CLI Missing Locally**: Neither `aws` nor `sam` is installed on this Windows host, and no AWS credentials are configured (`Stage D`).
2. **Stateful WebSockets on Lambda**: `EventConnectionManager` (`backend/app/websocket/manager.py`) holds WebSocket connections in memory. Pure Lambda + Mangum (`backend/app/lambda_handler.py`) handles REST endpoints only; live WebSockets require either a persistent `uvicorn` host (EC2 Free Tier) or refactoring to API Gateway WebSocket API + DynamoDB.
3. **SQLite Cannot Scale Across Stateless Lambdas**: SQLAlchemy relational models (`19` tables) should remain relational using **Amazon RDS PostgreSQL** (`db.t3.micro` Free Tier), not DynamoDB.
4. **12-Month Free Tier vs Always Free**: Amplify Hosting, API Gateway, RDS (`db.t3.micro`), and S3 Free Tiers are **12-month introductory** allowances (not Always Free) and require an AWS account with valid payment verification.
5. **NAT Gateways & SNS SMS Excluded**: NAT Gateways (~\$32+/mo) and SNS SMS (per-SMS charges) are strictly excluded to prevent personal spending.
