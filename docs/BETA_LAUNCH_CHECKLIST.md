# Productivy Public Beta Launch Checklist

## Current Phase Status
- **Phase 0 (GitHub Push & Kuro Isolation):** Done (`feat/kuro-tracker-wip` preserved separately; `main` clean & pushed)
- **Phase 1 (Deployment):** Neon Postgres 17 (`productivy`, Singapore) migrated & live; Upstash Redis ready; Render env vars (`DATABASE_URL` pooled + 50+ char `SECRET_KEY`) pending final paste
- **Phase 2 (Asset & UX Polish):** Done (`-94.9%` WebP backgrounds, `dist/` = `1.54 MB`, responsive grid/topbar, `/` & `Escape` shortcuts, zero native `alert`/`confirm`)
- **Phase 3 (Auth, Privacy & Trust):** Done (password change/reset, data export JSON, account delete, `/privacy`, CSP/Referrer/Permissions headers)
- **Phase 4 (Observability & Ops):** Done (`X-Request-ID` JSON logs, optional Sentry, daily GH Actions `flushexpiredtokens` cron, `OPERATIONS_RUNBOOK.md`)
- **Phase 5 (Scale & Power Features):** Optional post-beta (Web Push, recurring tasks, Google Calendar sync, Docker)
- **Phase 6 (Beta Launch & Feedback):** Done (3-step `OnboardingModal`, in-app `FeedbackModal` + Django Admin, `scripts/load_test.py`)

## Final Pre-Launch Smoke Steps (Once Render is Live)
1. Paste pooled Neon `DATABASE_URL`, `rediss://` Upstash `REDIS_URL`, and 50+ char `SECRET_KEY` in Render → wait for **Live**.
2. Run `python scripts/load_test.py --base-url https://<your-backend>.onrender.com --requests 50 --workers 10` — confirm `Errors: 0` and healthy P95 latency.
3. Add `DATABASE_URL` and `DJANGO_SECRET_KEY` to GitHub repo **Actions Secrets** so daily `maintenance.yml` runs automatically.
4. Register a fresh test user → complete the 3-step **OnboardingModal** → test **Auto-Plan Day**, **AI Reschedule**, **Dashboard tick-done**, **Pomodoro Float/PiP**, **Feedback**, **Export JSON**, and **Logout**.
5. Point UptimeRobot / BetterStack at `/api/health/` (every 5 min).
6. Check Django Admin (`/admin/users/userfeedback/`) regularly during beta to triage user bugs and feature ideas.
