# ShaadiShield AI — AWS Service Status

| AWS Service | Implemented Locally | Tested Locally | Connected to AWS | Tested Against AWS | Requires Paid Resources |
|---|---|---|---|---|---|
| **Amazon Cognito** | Yes (`CognitoAuthAdapter`) | Yes (`check_connection` -> `connected: false`) | No | No | No (Always Free up to 10k MAUs; SMS MFA excluded) |
| **Amazon DynamoDB** | Yes (`DynamoDBAdapter` PK/SK CRUD) | Yes (`test_dynamodb_s3_and_cloudwatch_adapters`) | No | No | No (Always Free 25 GB / 25 WCU-RCU) |
| **Amazon S3** | Yes (`S3StorageService` + presigned URLs) | Yes (`get_presigned_url` + `check_connection`) | No | No | Beyond 12-Month Free Tier (5 GB) |
| **AWS Lambda (5 functions)** | Yes (`aws-sam/template.yaml`) | Yes (8 Python Lambda unit tests) | No | No | No (Always Free 1M reqs/mo) |
| **Amazon SQS** | Yes (`QueueService`) | Yes (`check_connection`) | No | No | No (Always Free 1M reqs/mo) |
| **Amazon SNS** | Yes (`NotificationService`, SMS disabled) | Yes (`check_connection`) | No | No | **Yes if SMS enabled** (SMS disabled) |
| **Amazon CloudWatch** | Yes (`CloudWatchLogger`) | Yes (PII/secret stripping + `check_connection`) | No | No | No (Always Free 5 GB logs) |
| **AWS IAM** | Yes (`aws-sam/iam/least_privilege_policies.json`) | Policy JSON created | No | No | No |
| **Amazon Transcribe / Translate** | Not used as mandatory dependency | N/A | No | No | **Yes** (paid after trial) |
