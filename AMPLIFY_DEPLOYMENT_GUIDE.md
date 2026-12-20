# AWS Amplify Hosting Deployment Guide (Frontend)

> **Plan:** AWS Amplify Basic (Always Free hosting tier: 5 GB storage, 100 GB transfer, 1M requests/mo). Do not enable paid overages.

## 1. Connect Repository
1. Open **AWS Amplify Console** -> **Create new app** -> **GitHub**.
2. Select repository `ShaadiShield-AI` and branch `main`.
3. Amplify automatically detects `amplify.yml` at the repository root (`appRoot: frontend`, build output `dist`).

## 2. Environment Variables (Amplify Console -> Hosting -> Environment variables)
- `VITE_API_BASE_URL` = `https://<your-vercel-backend>.vercel.app`
- **Do NOT set `VITE_WS_BASE_URL`** when using Vercel Python Functions (Vercel serverless does not support persistent WebSockets; the frontend automatically uses HTTP polling-based announcement recovery).

## 3. SPA Fallback Routing (Amplify Console -> Hosting -> Rewrites and redirects)
Add rule:
- **Source address:** `</^[^.]+$|\.(?!(css|gif|ico|jpg|js|png|txt|svg|woff|ttf|map|json)$)([^.]+$)/>`
- **Target address:** `/index.html`
- **Type:** `200 (Rewrite)`
