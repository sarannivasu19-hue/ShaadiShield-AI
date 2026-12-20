# Phase 3 — AWS Integration Report

## 1. Adapter Architecture (`backend/app/services/adapters.py`)
Every AWS adapter implements `check_connection()` and a zero-cost local fallback:
- **Amazon Cognito (`CognitoAuthAdapter`)**: Uses `boto3.client("cognito-idp").describe_user_pool` when configured; falls back to local PBKDF2-HMAC-SHA256 + HS256 JWT.
- **Amazon DynamoDB (`DynamoDBAdapter`)**: Implements PK/SK `create_item`, `get_item`, `update_item`, `delete_item`, `query_by_pk` locally and `describe_table` health check when `AWS_DYNAMODB_TABLE` is configured.
- **Amazon S3 (`S3StorageService`)**: Implements `save_audio`, `save_bytes`, `get_presigned_url`, and `head_bucket` health check; falls back to local `uploads/`.
- **AWS Lambda (`LambdaAdvisoryService` & `aws-sam/`)**: 5 Lambda handlers (`GuestRegistrationFunction`, `SeatAllocationFunction`, `WinterAdvisoryFunction`, `AnnouncementProcessorFunction`, `ThankYouMessageProcessorFunction`) defined in `aws-sam/template.yaml`.
- **Amazon SQS (`QueueService`)** & **Amazon SNS (`NotificationService`)**: `get_queue_attributes` / `get_topic_attributes` health checks when configured; local immediate dispatch + WebSockets by default (SMS disabled).
- **Amazon CloudWatch (`CloudWatchLogger`)**: Strips sensitive keys (`password`, `token`, `secret`) and checks `describe_log_groups` when `AWS_CLOUDWATCH_LOG_GROUP` is set.
- **AWS IAM**: Scoped least-privilege policies defined in `aws-sam/iam/least_privilege_policies.json`.

## 2. Verification Classification
- **Implemented locally**: All 7 service adapters, `check_connection()` health checks, 5 SAM Lambda handlers, and IAM policy JSON.
- **Tested locally**: All 8 Lambda/adapter unit tests + `test_aws_adapters_report_unconnected_without_credentials` passed.
- **Connected to AWS**: **None** (no AWS credentials or cloud resources provisioned).
- **Tested against AWS**: **None** (no live AWS account calls made).
- **Requires paid resources / cost risk**: SNS SMS (per-SMS charges), Amazon Transcribe/Translate (not used).
