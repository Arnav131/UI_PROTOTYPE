# Production Deployment Readiness Audit & Runbook

> **Repository:** [https://github.com/Arnav131/UI_PROTOTYPE](https://github.com/Arnav131/UI_PROTOTYPE)  
> **Target Environment:** Multi-tenant Cloud Production Deployment  
> **Status:** AUDITED — Critical Blockers Identified  
> **Date:** 2026-11-01

---

## 1. Production Readiness Scorecard

| Category | Score | Current Status | Primary Blocker |
|---|:---:|---|---|
| **Backend Configuration** | ⚠️ 55% | Partial Fail-Safe Active | `STATIC_ROOT` missing; Throttling uses in-memory cache |
| **Frontend Configuration** | ⚠️ 40% | Builds Cleanly | Hardcoded `/api` base URL; no SPA rewrite fallback |
| **Database Architecture** | ❌ 25% | SQLite Only | SQLite tracked in Git; no PostgreSQL instance provisioned |
| **Security & Hardening** | ⚠️ 50% | JWT Rotation Active | Password validator bypass; cross-tenant goal IDOR |
| **External Integrations** | ❌ 10% | Undeployed | Gemini API not wired; no fallback error handling |
| **CI / CD & Operations** | ❌ 0% | Completely Missing | Zero GitHub Actions; zero Dockerfiles; no health check |
| **OVERALL READINESS** | **30%** | **NOT READY FOR PRODUCTION** | **Must resolve Phase A, B, and G blockers prior to launch** |

---

## 2. Detailed Readiness Breakdown

### 2.1 Backend Deployment Readiness

#### Configuration & Settings
- **`DEBUG` Flag:** Configured cleanly in `backend/config/settings.py#L23`. Defaults to `False` unless explicitly set to `True` in environment.
- **`SECRET_KEY` Fail-Safe:** Implemented in `settings.py#L34-L44`. Automatically raises `ImproperlyConfigured` if `DEBUG=False` and `SECRET_KEY` is missing, shorter than 50 characters, or starts with `django-insecure-`. Verified via unit tests.
- **`ALLOWED_HOSTS`:** Reads comma-delimited list from `ALLOWED_HOSTS` environment variable. Defaults to empty list in production when unset.
- **Static Files (`STATIC_ROOT`):** **BLOCKER.** `STATIC_ROOT` is NOT defined in `settings.py`. Running `python manage.py collectstatic` in production will raise `ImproperlyConfigured`.
  - *Required Fix:* Add `STATIC_ROOT = BASE_DIR / 'staticfiles'` and configure WhiteNoise or Nginx static file serving.
- **Security Headers & Cookies:**
  - `SESSION_COOKIE_SECURE = os.getenv('SESSION_COOKIE_SECURE', str(not DEBUG))`
  - `CSRF_COOKIE_SECURE = os.getenv('CSRF_COOKIE_SECURE', str(not DEBUG))`
  - `SECURE_SSL_REDIRECT = os.getenv('SECURE_SSL_REDIRECT', 'False')`
  - `SECURE_HSTS_SECONDS = int(os.getenv('SECURE_HSTS_SECONDS', '0'))`
  - *Recommendation:* Enable `SECURE_SSL_REDIRECT=True` and `SECURE_HSTS_SECONDS=31536000` in production environment.

#### Multi-Worker Caching & Throttling
- **Rate Limiting:** `LoginRateThrottle` (5/min) and `RegisterRateThrottle` (10/min) are active on authentication endpoints.
- **Cache Backend:** **BLOCKER.** Settings do not configure `CACHES`. DRF throttles default to Django's `LocMemCache`. In a multi-worker production deployment (e.g. Gunicorn with 4 workers), each worker process maintains an isolated in-memory cache, allowing clients to bypass rate limits by cycling through workers.
  - *Required Fix:* Configure Redis as the default Django cache backend:
  ```python
  CACHES = {
      'default': {
          'BACKEND': 'django.core.cache.backends.redis.RedisCache',
          'LOCATION': os.getenv('REDIS_URL', 'redis://127.0.0.1:6379/1'),
      }
  }
  ```

#### Health Checks & Monitoring
- **Health Check Endpoint:** **BLOCKER.** No `/api/health/` or `/healthz` route exists. Uptime monitors and load balancers cannot probe database or service health.
- **Application Error Logging:** Sentry / Rollbar is not integrated. Unhandled 500 errors will be logged only to stdout stream.

---

### 2.2 Frontend Deployment Readiness

#### Build Verification
- **Vite Production Build:** Verified passing. Running `npm run build` transforms 120 modules and outputs:
  - `dist/index.html` (0.94 kB / gzip: 0.50 kB)
  - `dist/assets/index-COE0-XD5.css` (20.42 kB / gzip: 4.60 kB)
  - `dist/assets/index-Bpy08PBM.js` (277.50 kB / gzip: 90.18 kB)
  - Build execution time: 1.29s.

#### API Base URL & Cross-Origin Configuration
- **Hardcoded Relative Base URL:** **BLOCKER.** `frontend/src/api/client.js#L12` hardcodes:
  ```javascript
  const API_BASE = "/api";
  ```
  If the frontend is hosted on a CDN (e.g. Vercel, Netlify, Cloudflare Pages) and the backend API is hosted on a separate subdomain (e.g. `api.productivityassistant.com` or `render.com`), all requests to `/api` will fail with 404 because the CDN has no reverse proxy to the backend.
  - *Required Fix:* Support environment variable:
  ```javascript
  const API_BASE = import.meta.env.VITE_API_BASE_URL || "/api";
  ```

#### SPA Routing Catch-All
- **Deep Linking / Page Reload:** **BLOCKER.** If a user navigates directly to `https://app.domain.com/tasks` or `https://app.domain.com/settings`, static web servers will attempt to find a physical file `/tasks/index.html` and return 404.
  - *Required Fix:* Add a redirect configuration file:
    - For Netlify / Cloudflare Pages: Create `frontend/public/_redirects` containing: `/* /index.html 200`.
    - For Vercel: Create `frontend/vercel.json` with rewrites rule.
    - For Nginx: `try_files $uri $uri/ /index.html;`.

---

### 2.3 Database Migration Strategy (SQLite → PostgreSQL / Supabase)

#### Schema Compatibility Assessment
- **Primary Keys:** The core model `Task` uses `UUIDField(default=uuid.uuid4, editable=False)`, which translates natively to PostgreSQL `UUID` type with indexing.
- **Foreign Keys:** `Task.user` and `Task.goal` use standard Django cascading and `SET_NULL` foreign keys, fully supported in PostgreSQL.
- **Ordering Case Expressions:** `Task.Meta.ordering` uses `models.Case` with `output_field=models.IntegerField()`. This is compatible with PostgreSQL SQL dialects.
- **Unapplied Migration:** `tasks.0003_alter_task_options` is currently unapplied in `db.sqlite3`. It must be migrated cleanly.

#### Migration Execution Procedure
```bash
# Step 1: Export existing clean development data from SQLite
cd backend
python -c "
import os, django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()
from django.core.management import call_command
with open('data_dump.json', 'w') as f:
    call_command('dumpdata', '--natural-foreign', '--natural-primary', exclude=['contenttypes', 'auth.permission'], stdout=f)
"

# Step 2: Configure PostgreSQL environment variables in .env
DB_NAME=productivity_prod
DB_USER=postgres
DB_PASSWORD=SecurePasswordHere123!
DB_HOST=aws-0-us-west-1.pooler.supabase.com
DB_PORT=6543

# Step 3: Run migrations against PostgreSQL
python manage.py migrate

# Step 4: Import verified clean data
python manage.py loaddata data_dump.json

# Step 5: Verify all records in PostgreSQL
python manage.py test
```

#### Rollback & Disaster Recovery
- Keep the verified SQLite database snapshot until PostgreSQL production tests pass 100%.
- Enable automated daily WAL-G or Supabase point-in-time recovery (PITR).

---

### 2.4 External Services & Gemini Integration

- **Key Management:** `GEMINI_API_KEY` is loaded via `os.getenv('GEMINI_API_KEY')` in `settings.py#L219`. Must never be hardcoded in repository files.
- **Quota & Cost Management:**
  - Gemini 2.0 Flash is recommended for real-time latency and lower token costs.
  - Rate limiting must be implemented at the Django view layer (`/api/assistant/chat/`) to prevent runaway user prompts.
- **Latency Budgeting:**
  - AI responses must have a strict timeout (e.g. 10s) to prevent Gunicorn workers from hanging.
  - Frontend must implement an animated loading state and cancel button.
- **Graceful Fallbacks:** If the Gemini API is unreachable or rate-limited, the assistant must return: *"Boss, I'm currently unable to reach my AI brain. You can still manage your tasks and view your schedule manually."*

---

## 3. Pre-Flight Production Checklist

```markdown
### 1. Repository Hygiene & Secrets
- [ ] 2,849 `node_modules` files removed from Git index.
- [ ] 67 `*.pyc` files removed from Git index.
- [ ] `backend/db.sqlite3` removed from Git index.
- [ ] Production `.env` generated with cryptographically random `SECRET_KEY` (>= 50 chars).
- [ ] Production `.env` not tracked in Git.

### 2. Backend Hardening
- [ ] `DEBUG=False` verified in production environment.
- [ ] `STATIC_ROOT` configured and `collectstatic` executed.
- [ ] Password validation enabled on user registration (SEC-02).
- [ ] Cross-tenant goal isolation enforced in TaskSerializer (SEC-03).
- [ ] User timezone middleware active (BUG-06).
- [ ] Redis cache configured for throttling and session storage (SEC-04).
- [ ] Gunicorn configured with 3–4 workers behind Nginx reverse proxy.
- [ ] `/api/health/` endpoint returns HTTP 200 with DB status.

### 3. Frontend Hardening
- [ ] `VITE_API_BASE_URL` configured to point to backend domain.
- [ ] SPA catch-all rewrite rule active on CDN.
- [ ] Task edit modal timezone shifting bug resolved (BUG-01).
- [ ] Schedule proposal confirmation API implemented and connected (BUG-02).
- [ ] Interactive schedule timeline rendered (BUG-03).
- [ ] Production build passes (`npm run build`).

### 4. Database
- [ ] PostgreSQL / Supabase provisioned with SSL enforcement.
- [ ] All migrations applied (`python manage.py showmigrations` shows all `[X]`).
- [ ] Connection pooler active on port 6543.
- [ ] Automated daily snapshots configured.

### 5. Post-Deployment Smoke Verification
- [ ] Register new test user and verify password policies reject weak passwords.
- [ ] Log in and verify JWT access and refresh tokens returned.
- [ ] Create task with 45m duration and verify auto-calculated end time.
- [ ] Navigate to Schedule page, request proposal, and click "Apply".
- [ ] Wait for scheduled task start time and verify in-app toast, browser notification, and voice reminder trigger once.
- [ ] Log out and verify tokens are invalidated.
```
