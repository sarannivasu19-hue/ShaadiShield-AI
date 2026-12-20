# ShaadiShield AI — Test & Validation Report

## 1. Automated Backend & AWS SAM Tests (`pytest`)
Command:
```powershell
cd backend
.\.venv\Scripts\python.exe -m pytest tests ..\aws-sam\tests -v
```

**Result: 20 passed, 0 failed** (1 Starlette `httpx` deprecation warning)

| Test | Scope | Result |
|---|---|---|
| `test_organizer_register_verify_refresh_reset_and_logout` | Registration, email verify, JWT refresh, password reset, logout revocation | PASSED |
| `test_admin_rbac_and_account_management` | Platform Admin RBAC (`403` for Organizer, `200` for Admin) & AWS status | PASSED |
| `test_01_organizer_login_and_dashboard` | Organizer auth & dashboard | PASSED |
| `test_02_03_create_event_and_qr_generation` | Event creation & single QR generation | PASSED |
| `test_04_05_06_guest_registration_seats_and_duplicate_prevention` | QR registration, consecutive seats, duplicate prevention | PASSED |
| `test_07_08_15_broadcast_personalized_and_offline_retrieval` | Personalized broadcasts & offline queue | PASSED |
| `test_09_10_11_voice_transcript_and_translation` | Voice upload, manual transcript & translation | PASSED |
| `test_12_weather_alert_approval` | Weather alert requires Organizer approval | PASSED |
| `test_13_14_attendance_and_authorization` | Attendance check-in, duplicate rejection, RBAC | PASSED |
| `test_16_seat_allocation_concurrency` | Concurrent registration seat uniqueness | PASSED |
| `test_17_wedding_info_auto_welcome_and_private_chat` | Wedding info, auto-welcome & private chat | PASSED |
| `test_thank_you_and_winter_recommendations_end_to_end` | Beyond the Celebration, `WinterAdvisoryFunction`, selected-guest broadcast, `DELETE /api/events/{id}` | PASSED |
| `test_guest_registration_lambda` | AWS SAM `GuestRegistrationFunction` | PASSED |
| `test_seat_allocation_lambda` | AWS SAM `SeatAllocationFunction` | PASSED |
| `test_announcement_processor_lambda` | AWS SAM `AnnouncementProcessorFunction` | PASSED |
| `test_thank_you_processor_lambda` | AWS SAM `ThankYouMessageProcessorFunction` | PASSED |
| `test_dynamodb_s3_and_cloudwatch_adapters` | `DynamoDBAdapter`, `S3StorageService.get_presigned_url`, `CloudWatchLogger` | PASSED |
| `test_winter_advisory_cold_weather` | AWS SAM `WinterAdvisoryFunction` cold weather | PASSED |
| `test_winter_advisory_heavy_rain` | AWS SAM `WinterAdvisoryFunction` heavy rain | PASSED |
| `test_winter_advisory_clear_weather` | AWS SAM `WinterAdvisoryFunction` clear weather | PASSED |

## 2. Frontend Type Check & Production Build
Command:
```powershell
cd frontend
npx tsc --noEmit
npm run build
```
**Result:** Both exited with code `0` (`dist/assets/index-4Aqf1QG9.js`, `dist/assets/index-DJiP1oLt.css`).

## 3. Known Limitations & Cloud Status
- **Cloud Deployment**: Not deployed to live AWS; all AWS SAM Lambda handlers and adapters are verified locally at \$0.00 cost.
- **AWS SAM CLI**: `sam` CLI is not installed in `PATH` on this machine, so Lambda handlers were invoked directly in Python.
- **Voice Transcription & Translation**: Uses honest manual transcripts and clearly labelled demo phrase translations; paid Amazon Transcribe/Translate are not enabled.
- **SMS**: Disabled by design to prevent per-SMS carrier charges.
