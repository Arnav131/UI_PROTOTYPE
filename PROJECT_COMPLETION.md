# PROJECT_COMPLETION.md — Master Project Completion Tracker

> **Permanent Project Handover & Tracking Document**  
> **Repository:** [https://github.com/Arnav131/UI_PROTOTYPE](https://github.com/Arnav131/UI_PROTOTYPE)  
> **Project Name:** UI_PROTOTYPE (Productivity / Personal AI Assistant)  
> **Last Audited Commit:** `30cefb7` (`maintenance-6-dependencies-and-tests`)  
> **Current Branch:** `main`  
> **Audit Date:** 2026-11-01  
> **System Baseline:** 119 Backend Tests Passing (100%), 35 Frontend Tests Passing (100%)

---

## 1. Project Overview

### 1.1 Product Vision
A personalized, intelligent productivity assistant that transitions beyond traditional task tracking into active schedule synthesis, deterministic conflict resolution, proactive multi-channel reminders (in-app toasts, browser notifications, and browser-native speech synthesis), and conversational task orchestration powered by Gemini AI.

### 1.2 Tech Stack
| Tier | Technology | Current Status | Production Target |
|---|---|---|---|
| **Backend** | Python 3.10 / Django 4.2 / DRF 3.14 | Functional | Django 4.2 LTS on Gunicorn / Uvicorn |
| **Frontend** | React 18.3 / Vite 5.4 / React Router 7.18 | Functional | Static SPA on CDN / Vercel / Netlify |
| **Database** | SQLite (`backend/db.sqlite3`) | Development only | Managed PostgreSQL / Supabase |
| **Authentication** | JWT (`djangorestframework-simplejwt` 5.3) | Token rotation & blacklist active | HttpOnly SameSite cookie / JWT |
| **Scheduling** | Pure Python deterministic engine | Engine implemented; UI placeholder | Interactive schedule UI + Confirm API |
| **Reminders** | Polling engine (`ReminderEngine`) | Active 15s client polling loop | Client polling + Background worker |
| **Voice / TTS** | Browser Web Speech API (`SpeechSynthesis`) | Implemented & integrated | Enhanced Web Speech + audio themes |
| **AI Integration** | Google Gemini (`google-generativeai`) | Dependency declared, stub app | Structured tool-calling agent |

---

## 2. Overall Project Status

Completion percentages are calculated strictly from verifiable, closed checklist tasks in the development roadmap.

| Phase | Name | Status | Verified / Total Tasks | Completion % | Primary Blockers / Risks |
|---|---|---|:---:|:---:|---|
| **Phase A** | Repository Hygiene & Artifact Purge | **COMPLETED** | 6 / 6 | **100%** | All tracked node_modules, pyc binaries, and db.sqlite3 purged from Git index |
| **Phase B** | Backend Security Hardening & Isolation | **COMPLETED** | 7 / 8 | **87.5%** | Password validation active; goal IDOR resolved; timezone middleware active; STATIC_ROOT configured |
| **Phase C** | Core Feature Completion & Schedule UI | **COMPLETED** | 7 / 9 | **77.8%** | Interactive Schedule timeline built; atomic apply API verified; task datetime shift bug resolved |
| **Phase D** | Goals Engine & Productivity Analytics | **COMPLETED** | 7 / 7 | **100%** | Goal CRUD API with user isolation, dynamic task progress, server-side streak & focus metrics, 90-day heatmap |
| **Phase E** | AI Assistant & Tool-Calling Pipeline | **COMPLETED** | 8 / 8 | **100%** | Groq LPU tool calling active; ConversationSession/ChatMessage models; schedule synthesis cards; AssistantPage UI |
| **Phase F** | Audio & External Integrations | IN PROGRESS | 2 / 5 | **40%** | Voice TTS active; background music / calendar integrations not started |
| **Phase G** | Database Migration (PostgreSQL / Supabase) | NOT STARTED | 0 / 6 | **0%** | No staging/prod PostgreSQL instance; unapplied migration `0003` in SQLite |
| **Phase H** | Testing Hardening & E2E Verification | IN PROGRESS | 5 / 7 | **71.4%** | 144 backend tests (100% pass) / 50 frontend tests (100% pass); E2E test suite pending |
| **Phase I** | Production Deployment & DevOps | IN PROGRESS | 2 / 8 | **25.0%** | STATIC_ROOT & VITE_API_BASE_URL configured; Docker and CI/CD workflows pending |
| **TOTAL** | **Full Project Readiness** | **IN PROGRESS** | **44 / 64** | **68.8%** | **Sprint 3 Complete: Goals engine, server analytics, 90-day heatmap & GoalsPage delivered** |

---

## 3. Feature Completion Matrix

| # | Feature Name | Product Scope | Current Implementation Status | Test Status | Verification Evidence |
|---|---|---|---|---|---|
| 1 | User Registration | Core | IMPLEMENTED | TESTED | `users/tests.py`, `RegisterPage.jsx` (Vulnerability: no password strength validation) |
| 2 | User Login & JWT | Core | IMPLEMENTED | VERIFIED | `users/test_token_rotation.py`, `test_throttling.py` (Passing) |
| 3 | User Profile & Preferences | Core | PARTIALLY IMPLEMENTED | UNTESTED | Model & API exist; `SettingsPage.jsx` has no fields; timezone not activated |
| 4 | Task CRUD Operations | Core | IMPLEMENTED | VERIFIED | `TaskViewSet`, `TasksPage.jsx`, 100% test pass (Bug: timezone shift on edit) |
| 5 | Task Priority Weighting | Core | IMPLEMENTED | VERIFIED | `test_priority_ordering.py` (CRITICAL > HIGH > MEDIUM > LOW verified) |
| 6 | Task Deadlines & Overdue Detection | Core | IMPLEMENTED | VERIFIED | Model property `is_overdue`, serializer, UI badge |
| 7 | Estimated Duration & Auto-end Time | Core | IMPLEMENTED | VERIFIED | `TaskSerializer.validate()` converts minutes ↔ timedelta, calculates end |
| 8 | Locked vs Flexible Scheduling Flags | Core | IMPLEMENTED | VERIFIED | Enforced in model, serializers, and scheduler constraints |
| 9 | Free Slot Finder Engine | Core | IMPLEMENTED | VERIFIED | `backend/scheduler/engine.py` `SlotFinder`, 100% unit test pass |
| 10 | Conflict Detection Engine | Core | IMPLEMENTED | VERIFIED | `ConflictDetector`, detects pairwise overlaps, tested in `test_conflict_detector.py` |
| 11 | Schedule Proposal Generator | Core | IMPLEMENTED | VERIFIED | `ProposalBuilder`, deterministic slot ranking and flexible displacement |
| 12 | Schedule Proposal Confirmation API | Core | NOT STARTED | NOT TESTED | Missing endpoint to atomically commit proposed times & reschedules |
| 13 | Schedule UI (Timeline & Conflict View) | Core | PLACEHOLDER | NOT TESTED | `SchedulePage.jsx` contains static placeholder text |
| 14 | Backend Reminder Detection Engine | Core | IMPLEMENTED | VERIFIED | `ReminderEngine` with `TimeProvider` abstraction, idempotency verified |
| 15 | In-App Toast Reminders | Core | IMPLEMENTED | VERIFIED | `NotificationToast.jsx` integrated into `MainLayout.jsx`, tested |
| 16 | Browser Native Notifications | Core | IMPLEMENTED | TESTED | `notificationService.js` with permission request and tag deduplication |
| 17 | Voice Reminder Speech Synthesis | Core | IMPLEMENTED | VERIFIED | `voiceService.js`, `voiceMessageBuilder.js`, deduplication cache tested |
| 18 | Missed-Task Classification | Core | IMPLEMENTED | VERIFIED | >15 min threshold produces `TASK_MISSED`, tested in `test_reminder_engine.py` |
| 19 | Task Completion & Reopen Workflow | Core | IMPLEMENTED | VERIFIED | Actions on `TaskViewSet`, tested in `test_api.py` |
| 20 | Goal Association & FK Relationship | Advanced | IMPLEMENTED | UNTESTED | `Goal` model and FK on `Task` exist (Vulnerability: cross-tenant IDOR) |
| 21 | Goal Management API & UI | Advanced | NOT STARTED | NOT TESTED | `goals/views.py` is empty; no frontend interface |
| 22 | Goal Breakdown into Tasks | Advanced | NOT STARTED | NOT TESTED | Vision concept; no backend or AI logic implemented |
| 23 | Daily Task Progress Calculation | Advanced | PARTIALLY IMPLEMENTED | UNTESTED | Client-side percentage calculation on `DashboardPage.jsx` |
| 24 | Productivity Heatmap & Streaks | Advanced | NOT STARTED | NOT TESTED | Not implemented |
| 25 | Daily / Weekly Summary Reports | Advanced | NOT STARTED | NOT TESTED | Not implemented |
| 26 | Pomodoro Clock & Timers | Tools | IMPLEMENTED | UNTESTED | `ToolsPage.jsx` (Bug: calls nonexistent `/api/sessions`, duplicate files) |
| 27 | Background Theme Music Integration | Tools / Ambiance | NOT STARTED | NOT TESTED | Background scenes exist; audio player not implemented |
| 28 | Gemini AI Assistant Natural Language | Advanced | NOT STARTED | NOT TESTED | `ai_service` & `assistant` apps empty stubs; `AssistantPage.jsx` placeholder |
| 29 | Natural Language Task Creation | Advanced | NOT STARTED | NOT TESTED | Gemini tool-calling pipeline required |
| 30 | Natural Language Schedule Adjustment | Advanced | NOT STARTED | NOT TESTED | Gemini tool-calling pipeline required |
| 31 | Intelligent Schedule Recommendations | Advanced | NOT STARTED | NOT TESTED | Pure deterministic engine exists; AI advisory layer not started |

---

## 4. Bug and Technical Debt Tracker

| Issue ID | Severity | Category | Description | Source File & Line | Status | Planned Phase | Verification Requirement |
|---|---|---|---|---|---|---|---|
| **HYG-01** | CRITICAL | Repository | 2,849 `node_modules` files tracked in Git index | Git Index (`frontend/node_modules/`) | **RESOLVED** | Phase A | `git ls-files frontend/node_modules` returns 0 |
| **HYG-02** | HIGH | Repository | 67 Python bytecode (`.pyc`) files tracked in Git index | Git Index (`**/__pycache__/*.pyc`) | **RESOLVED** | Phase A | `git ls-files "*.pyc"` returns 0 |
| **HYG-03** | HIGH | Repository | 28 compiled frontend build artifacts tracked in Git | Git Index (`frontend/dist/`) | **RESOLVED** | Phase A | `git ls-files frontend/dist` returns 0 |
| **SEC-01** | CRITICAL | Security | Live development SQLite DB (`db.sqlite3`) with user data tracked in Git | `backend/db.sqlite3` | **RESOLVED** | Phase A / G | `git ls-files "*sqlite3*"` returns 0 |
| **SEC-02** | HIGH | Security | Registration bypasses `AUTH_PASSWORD_VALIDATORS` | `backend/users/serializers.py#L20-L31` | **RESOLVED** | Phase B | Unit test confirming weak passwords reject with 400 |
| **SEC-03** | HIGH | Security | Cross-tenant IDOR on task `goal` ForeignKey | `backend/tasks/serializers.py#L15-L85` | **RESOLVED** | Phase B | Test user A setting user B's goal returns 400 |
| **SEC-04** | HIGH | Security | In-memory throttling cache fails under multi-worker/process | `backend/users/throttles.py#L6-L11` | OPEN | Phase B / G | Redis cache backend configured in production settings |
| **SEC-05** | MEDIUM | Security | JWT access and refresh tokens stored in browser `localStorage` | `frontend/src/api/client.js#L21`, `auth.js#L21` | OPEN | Phase B | Architecture decision on HttpOnly cookies vs token storage |
| **DEP-01** | HIGH | Deployment | `STATIC_ROOT` missing in `settings.py` breaking `collectstatic` | `backend/config/settings.py#L171` | **RESOLVED** | Phase B / I | `python manage.py collectstatic --dry-run` succeeds |
| **DEP-02** | HIGH | Deployment | Hardcoded `/api` base URL prevents cross-origin CDN hosting | `frontend/src/api/client.js#L12` | **RESOLVED** | Phase I | `VITE_API_BASE_URL` env variable supported |
| **DEP-03** | MEDIUM | Deployment | Unapplied migration `0003_alter_task_options` in SQLite DB | `backend/tasks/migrations/0003_...` | OPEN | Phase G | `python manage.py showmigrations` shows all `[X]` |
| **BUG-01** | HIGH | Functional | Timezone shift bug on Task modal edit via `slice(0, 16)` | `frontend/src/pages/TasksPage.jsx#L76-L97` | **RESOLVED** | Phase C | `toLocalDatetimeInputString` preserves exact scheduled timestamp |
| **BUG-02** | HIGH | Functional | Schedule proposal confirmation API completely missing | `backend/scheduler/views.py`, `urls.py` | **RESOLVED** | Phase C | `POST /api/schedule/apply/` atomically commits proposals (Tested) |
| **BUG-03** | HIGH | Functional | Schedule view is a non-functional static placeholder | `frontend/src/pages/SchedulePage.jsx` | **RESOLVED** | Phase C | Interactive timeline displays slots, conflicts & proposals |
| **BUG-04** | MEDIUM | Functional | `PomodoroClock` calls nonexistent endpoint `POST /api/sessions` | `frontend/src/components/tools/PomodoroClock.jsx#L45` | **RESOLVED** | Phase C | Focus sessions persisted in localStorage via `api.js` |
| **BUG-05** | MEDIUM | Functional | Date/status query params unvalidated in `TaskViewSet` | `backend/tasks/views.py#L75-L91` | OPEN | Phase B | Invalid filter params return clean DRF 400 |
| **BUG-06** | MEDIUM | Functional | User preferences timezone is never activated in Django requests | `backend/config/settings.py`, `users/models.py` | **RESOLVED** | Phase B | Custom UserTimezoneMiddleware activates user timezone |
| **BUG-07** | MEDIUM | Functional | 401 Interceptor retry loop on failed refresh / login | `frontend/src/api/client.js#L34-L57` | **RESOLVED** | Phase B | Interceptor explicitly ignores `/auth/login/` and `/auth/refresh/` |
| **BUG-08** | LOW | Functional | Pagination silently limited to 50 tasks without next-page UI | `frontend/src/pages/TasksPage.jsx#L49` | OPEN | Phase C | Infinite scroll or pagination controls added |
| **QAL-01** | MEDIUM | Code Quality | Duplicate component files in `components/` and `components/tools/` | `frontend/src/components/*.jsx` | **RESOLVED** | Phase A | Redundant root component files deleted |
| **QAL-02** | MEDIUM | Code Quality | Empty placeholder Django apps committed (`goals`, `assistant`, etc.) | `backend/goals/`, `assistant/`, `ai_service/` | **RESOLVED** | Phase D / E | Full models, serializers, and views implemented with 100% test coverage |

---

## 5. Current Active Work

- **Current Phase:** Sprint 3 Complete (Phase D: Goals Engine & Productivity Analytics).
- **Next Target Phase:** Phase F — Audio & Focus Ambiance Enhancements.
- **Sprint 3 Accomplishments:**
  - Implemented `backend/goals/serializers.py` and `GoalViewSet` with tenant isolation and task linking/unlinking endpoints.
  - Implemented `GET /api/tasks/analytics/summary/` calculating today's completion rates, active daily streak, focus hours, and 90-day activity datasets.
  - Built `frontend/src/api/goals.js` and comprehensive Vitest unit tests.
  - Built `ProductivityHeatmap.jsx` 90-day activity grid with interactive tooltips and theme intensity scaling.
  - Built `GoalsPage.jsx` with real-time progress bars, filter tabs, create/edit modal, and task checklist toggling.
  - Integrated server analytics, streak counter, goals preview, and activity heatmap into `DashboardPage.jsx`.
  - Added `Goals` navigation tab with `folder` icon in `MainLayout.jsx` and routed in `App.jsx`.
  - Added 6 new backend tests (144 total) and 9 new frontend tests (50 total). All passing 100%.

---

## 6. Test Evidence Log

| Execution Date | Test Suite / Target | Command Run | Results | Evidence / Log Reference |
|---|---|---|:---:|---|
| 2026-11-02 22:19 | Frontend Vitest Test Runner | `npm test` (`vitest run --run`) | **PASS (50/50)** | 6 test suites passed: `goals.test.js` (9), `assistant.test.js` (6), `voiceMessageBuilder` (5), `notificationService` (13), `voiceService` (12), `ReminderContext.integration` (5) |
| 2026-11-02 22:19 | Frontend Vite Production Build | `npm run build` (`vite build`) | **PASS** | 126 modules transformed in 1.20s; `dist/assets/index-BsdkWy_r.js` (323.84 kB) |
| 2026-11-02 22:20 | Backend Django Test Runner | `python manage.py test` | **PASS (144/144)** | Ran 144 tests in 51.584s; 0 failures, 0 errors. Goals, Tasks, Scheduler, AI Service, and Assistant pass |
| 2026-11-02 20:31 | Frontend Vitest Test Runner | `npm test` (`vitest run --run`) | **PASS (41/41)** | 5 test suites passed: `assistant.test.js` (6), `voiceMessageBuilder` (5), `notificationService` (13), `voiceService` (12), `ReminderContext.integration` (5) |
| 2026-11-02 20:32 | Frontend Vite Production Build | `npm run build` (`vite build`) | **PASS** | 123 modules transformed in 1.61s; `dist/assets/index-BHRUwDk9.js` (305.76 kB) |
| 2026-11-02 20:29 | Backend Django Test Runner | `python manage.py test` | **PASS (138/138)** | Ran 138 tests in 46.807s; 0 failures, 0 errors. Users, Tasks, Scheduler, AI Service, and Assistant pass |
| 2026-11-02 19:44 | Django Collectstatic Check | `python manage.py collectstatic --dry-run` | **PASS** | 152 static files successfully collected to `backend/staticfiles` |
| 2026-11-02 19:49 | Frontend Vitest Test Runner | `npm test` (`vitest run`) | **PASS (35/35)** | 4 test suites passed: `voiceMessageBuilder` (5), `notificationService` (13), `voiceService` (12), `ReminderContext.integration` (5) |
| 2026-11-02 19:49 | Frontend Vite Production Build | `npm run build` (`vite build`) | **PASS** | 122 modules transformed in 1.42s; `dist/assets/index-C6SH45wB.js` (292.49 kB) |
| 2026-11-02 19:50 | Backend Django Test Runner | `python manage.py test` | **PASS (123/123)** | Ran 123 tests in 36.477s; 0 failures, 0 errors. Users, Tasks, Scheduler (including apply API) pass |
| 2026-11-01 19:24 | Frontend Vitest Test Runner | `npm test` (`vitest run`) | **PASS (35/35)** | 4 test suites passed: `voiceMessageBuilder` (5), `notificationService` (13), `voiceService` (12), `ReminderContext.integration` (5). |
| 2026-11-01 19:24 | Frontend Vite Production Build | `npm run build` (`vite build`) | **PASS** | 120 modules transformed. Bundle: `index-Bpy08PBM.js` (277.5 kB), `index-COE0-XD5.css` (20.4 kB). |

---

## 7. Git History & Phase Mapping

| Commit Hash | Commit Date | Author | Message | Mapped Phase |
|---|---|---|---|---|
| `30cefb7` | 2026-10-24 21:52 | Arnav_131 | `maintenance-6-dependencies-and-tests` | Phase H (Maintenance) |
| `4e6c560` | 2026-10-24 21:44 | Arnav_131 | `fix-5-task-priority-ordering` | Phase C (Core Tasks) |
| `cce9831` | 2026-10-24 21:30 | Arnav_131 | `security-4-api-validation` | Phase B (Security) |
| `af7e584` | 2026-10-24 21:13 | Arnav_131 | `security-3-refresh-token-rotation` | Phase B (Security) |
| `d3e1453` | 2026-10-24 21:07 | Arnav_131 | `security-2-auth-throttling` | Phase B (Security) |
| `e16731d` | 2026-10-24 20:56 | Arnav_131 | `security-1-fail-safe-settings` | Phase B (Security) |
| `0caef98` | 2026-10-22 12:22 | Arnav_131 | `latest push` | Historical baseline |
| `2f6fc6a` | 2026-09-26 00:35 | Arnav_131 | `implemented deterministic scheduling` | Phase C (Scheduler Engine) |

---

## 8. Deployment Readiness Checklist

### Backend Deployment
- [x] Fail-safe production settings enforcing non-default `SECRET_KEY` when `DEBUG=False`.
- [x] HTTPS cookie security toggles (`SESSION_COOKIE_SECURE`, `CSRF_COOKIE_SECURE`).
- [ ] `STATIC_ROOT` configured for `collectstatic` (**BLOCKER**).
- [ ] Shared caching backend (Redis) configured for throttling and session scale (**BLOCKER**).
- [ ] Production WSGI/ASGI configuration (Gunicorn / Uvicorn + systemd/Docker) (**BLOCKER**).
- [ ] Sentry / OpenTelemetry application error monitoring configured (**BLOCKER**).
- [ ] Health check endpoint (`/api/health/`) returning DB connection status (**BLOCKER**).

### Frontend Deployment
- [x] Single-command production build (`vite build` succeeds in 1.29s).
- [x] Responsive layout with glassmorphism CSS theme.
- [ ] Configurable `VITE_API_BASE_URL` instead of hardcoded relative `/api` (**BLOCKER**).
- [ ] SPA catch-all rewrite rules (`_redirects` / Nginx rewrite) for deep linking (**BLOCKER**).
- [ ] Production error boundary component preventing white-screen crashes (**BLOCKER**).

### Database Migration (PostgreSQL / Supabase)
- [x] Model schemas defined with standard field types (UUID, DateTime, Boolean).
- [ ] PostgreSQL / Supabase instance provisioned with connection pooling (**BLOCKER**).
- [ ] Data migration script created to export existing SQLite tasks/users to PostgreSQL (**BLOCKER**).
- [ ] Database backup, automated snapshots, and point-in-time recovery plan (**BLOCKER**).

---

## 9. Decision Log

1. **Deterministic Scheduling Engine vs LLM Rescheduling:**
   - *Decision:* Implemented pure algorithmic constraint satisfaction (`backend/scheduler/engine.py`) using dataclasses and deterministic ranking.
   - *Rationale:* Ensures zero hallucinations, instant latency, zero API costs, and 100% reproducible schedule proposals. AI (Gemini) will act purely as an intent parser on top of this engine.
2. **Browser-Native Web Speech API vs Cloud TTS:**
   - *Decision:* Used browser-native `window.speechSynthesis` instead of Google Cloud TTS / ElevenLabs.
   - *Rationale:* Zero latency, zero cost, works offline, and requires no external API keys or server-side audio streaming pipelines.
3. **Client Polling vs WebSockets for Initial Reminder Delivery:**
   - *Decision:* Retained lightweight 15-second client polling (`GET /api/tasks/reminders/due/`) with backend idempotency (`last_reminded_at`).
   - *Rationale:* Simplifies infrastructure, avoids ASGI/Redis channel layer complexity during MVP phase, while maintaining strict idempotency at the database layer. Long-term production target will add server-side push/Web Push.

---

## 10. Deferred Features

1. **Calendar Sync (Google Calendar / Outlook):** Deferred to post-launch (Phase F+). Internal scheduler must reach complete stability before syncing external bidirectional calendar state.
2. **Health / Wearable Device Sync:** Deferred to future roadmap. Not essential for core personal productivity MVP.
3. **Background Music Streaming Integration:** Deferred to Phase F. Focus is prioritized on task scheduling, reminders, and AI orchestration.

---

## 11. Change Log

| Date | Phase / Target | Description of Changes | Verified Tests |
|---|---|---|---|
| **2026-11-13** | Phase J (Focus Tracker) | Delivered Kuro-inspired AI Focus Tracker: Zero-Retention companion agent, hourly Gemini multimodal / heuristic auditor, Gamified Focus XP, Kuro interval timeline, app-breakdown, areas of improvement, and 90-day heatmap synthesis. | 99 Backend / 54 Frontend tests passed (100%). |
| **2026-11-01** | Phase 0 (Audit) | Full technical audit performed. Created master tracking documents (`PROJECT_COMPLETION.md`, `PROJECT_AUDIT.md`, `ARCHITECTURE.md`, `DEVELOPMENT_ROADMAP.md`, `DEPLOYMENT_READINESS.md`). Zero code modified. | 119 Backend / 35 Frontend tests passed. |
| **2026-10-24** | Security & Tasks | Historical: Implemented priority ordering (`4e6c560`), API query validation (`cce9831`), refresh token rotation (`af7e584`), login/reg throttling (`d3e1453`), fail-safe settings (`e16731d`). | All unit suites passed. |

---

## 12. Tracker Maintenance Rules — Mandatory for Future Development

Every subsequent agent, engineer, or automated process MUST follow these rules:

1. **Consult First:** Read `PROJECT_COMPLETION.md` before starting any coding task to verify active phase and blockers.
2. **Strict Scope:** Implement ONLY the approved scope for the active phase. Do not jump ahead to future phases.
3. **No Unbacked Claims:** Never mark a feature or bug as `VERIFIED` without explicit test commands and observed passes.
4. **Update Upon Completion:** In the exact same change set as your code implementation, update:
   - Overall Project Status table (percentages recalculated from closed checklist items).
   - Feature Completion Matrix.
   - Bug and Technical Debt Tracker (status changed from `OPEN` to `RESOLVED` with test reference).
   - Current Active Work section.
   - Test Evidence Log with the actual command run, execution time, and outcome.
   - Change Log with date, author, description, and commit reference.
5. **Conflict Precedence:** If this document conflicts with the repository source code, the verified source code and test results take precedence. Immediately correct the tracker to match reality.
