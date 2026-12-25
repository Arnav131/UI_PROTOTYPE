# Productivy Operations & Recovery Runbook

## 1. Environment Variables (Production)

| Variable | Required | Where | Purpose |
|---|:---:|---|---|
| `DEBUG` | Yes | Backend | Must be `"False"` in production |
| `SECRET_KEY` | Yes | Backend | Cryptographically random, `>= 50` chars (`python -c "import secrets; print(secrets.token_urlsafe(50))"`) |
| `DATABASE_URL` | Yes | Backend + GH Secrets | Pooled Neon Postgres connection string (`postgresql://...-pooler.../productivity_db?sslmode=require`) |
| `REDIS_URL` | Recommended | Backend | Upstash TLS Redis (`rediss://default:...@...upstash.io:6379`) for shared multi-worker throttling |
| `GROQ_API_KEY` | Optional | Backend | Enables AI-assisted reschedule explanations & optional Assistant chat |
| `GROQ_MODEL` | Optional | Backend | Defaults to `llama-3.3-70b-versatile` |
| `FRONTEND_URL` | Yes | Backend | Used in password reset links (`https://productivity-frontend.onrender.com`) |
| `ALLOWED_HOSTS` | Yes | Backend | Exact backend hostname(s) (e.g. `.onrender.com`) |
| `CORS_ALLOWED_ORIGINS` | Yes | Backend | Exact frontend origin(s), comma-separated |
| `EMAIL_HOST` / `EMAIL_PORT` / `EMAIL_HOST_USER` / `EMAIL_HOST_PASSWORD` / `DEFAULT_FROM_EMAIL` | Optional | Backend | Enables real SMTP password reset emails (console fallback when unset) |
| `SENTRY_DSN` / `SENTRY_ENVIRONMENT` / `SENTRY_TRACES_SAMPLE_RATE` | Optional | Backend | Enables Sentry error capture (`send_default_pii=False`) |
| `VITE_API_BASE_URL` | Yes | Frontend | Full API URL ending in `/api` |

## 2. Scheduled Maintenance (Free GitHub Actions Cron)

- Workflow: `.github/workflows/maintenance.yml` (runs daily at `03:00 UTC` + manual trigger).
- Add two GitHub repository secrets (**Settings → Secrets and variables → Actions**):
  - `DATABASE_URL` (pooled Neon URL)
  - `DJANGO_SECRET_KEY` (same 50+ char key used on Render)
- Automatically prunes expired rows from `token_blacklist`.

## 3. Uptime Monitoring & Alerting

- Point **UptimeRobot** or **BetterStack** (free tier) at:
  - `GET https://<your-backend>.onrender.com/api/health/` every **5 minutes**
  - Alert on any non-`200` status (`503` means DB probe failed) or timeout > 10s.
- Every API response includes `X-Request-ID` — match it against Render JSON logs (`http.request` logger) to trace any user-reported error without logging PII or tokens.

## 4. Rollback & Safe Migrations

1. **Instant App Rollback:** In Render Dashboard → `productivity-backend` / `productivity-frontend` → **Events** → click **Rollback** on the last healthy deploy.
2. **Migration Policy (Expand & Contract):** Never drop or rename a column in the same deploy that removes code referencing it. Add new nullable columns first, deploy code, backfill, then remove old columns in a later release.
3. **Database Recovery (Neon):** Use **Neon Console → Branches → Restore** (Point-in-Time Recovery) or test migrations against a temporary Neon branch before running on `main`.
