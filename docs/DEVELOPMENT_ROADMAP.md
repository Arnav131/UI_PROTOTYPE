# Master Development Roadmap: Current State to Production

> **Repository:** [https://github.com/Arnav131/UI_PROTOTYPE](https://github.com/Arnav131/UI_PROTOTYPE)  
> **Target:** Stable, Secure, Production-Ready Personal Productivity Assistant  
> **Last Audited Commit:** `30cefb7`  
> **Date:** 2026-11-01

---

## 1. Roadmap Overview & Dependency Graph

```mermaid
graph TD
    PhaseA["Phase A: Repository Hygiene & Artifact Purge"]
    PhaseB["Phase B: Backend Security Hardening & Isolation"]
    PhaseC["Phase C: Core Feature Completion & Schedule UI"]
    PhaseD["Phase D: Goals Engine & Productivity Analytics"]
    PhaseE["Phase E: Gemini AI Assistant & Tool Calling"]
    PhaseF["Phase F: Audio & Focus Ambiance"]
    PhaseG["Phase G: Database Migration (PostgreSQL / Supabase)"]
    PhaseH["Phase H: Quality Engineering & E2E Testing"]
    PhaseI["Phase I: Production Deployment & DevOps"]

    PhaseA --> PhaseB
    PhaseB --> PhaseC
    PhaseC --> PhaseD
    PhaseC --> PhaseE
    PhaseC --> PhaseF
    PhaseB --> PhaseG
    PhaseD --> PhaseH
    PhaseE --> PhaseH
    PhaseG --> PhaseI
    PhaseH --> PhaseI
```

---

## 2. Phase-by-Phase Engineering Blueprint

---

### Phase A — Repository Hygiene & Artifact Purge

#### 1. Objective
Purge all compiled binaries, node modules, build artifacts, and tracked SQLite databases from the Git index. Restore a clean working tree and enforce strict `.gitignore` rules.

#### 2. Current State
- 2,849 `node_modules` files, 67 `.pyc` files, 28 `dist` files, and `backend/db.sqlite3` are committed in the Git index.
- Running tests generates uncommitted changes to `.pyc` and `_metadata.json` files that are tracked.
- Duplicate component files exist in `frontend/src/components/`.

#### 3. Scope
Git index maintenance, `.gitignore` enhancement, redundant file deletion, clean repository verification. Zero application logic changes.

#### 4. Exact Tasks
- `A.1`: Untrack `frontend/node_modules/` from Git index via `git rm -r --cached`.
- `A.2`: Untrack all `*.pyc` files from Git index via `git rm --cached`.
- `A.3`: Untrack `frontend/dist/` build artifacts from Git index via `git rm -r --cached`.
- `A.4`: Untrack `backend/db.sqlite3` from Git index via `git rm --cached`.
- `A.5`: Delete duplicate components in `frontend/src/components/` (`LiveClock.jsx`, `PomodoroClock.jsx`, `TimerStopwatch.jsx`, `YearCountdown.jsx`).
- `A.6`: Audit and tighten root `.gitignore` to prevent re-staging of artifacts.

#### 5. Backend Work
None (index untracking only).

#### 6. Frontend Work
Delete the 4 duplicate component files in `frontend/src/components/` (the canonical versions in `frontend/src/components/tools/` remain active).

#### 7. Database Changes
Untrack development SQLite database from version control.

#### 8. External Dependencies
None.

#### 9. Security Considerations
Removes committed user records and passwords in `db.sqlite3` from future commits.

#### 10. Testing Requirements
Verify that running `python manage.py test` and `npm test` leaves `git status --short` completely clean.

#### 11. Acceptance Criteria
- `git ls-files frontend/node_modules` returns 0.
- `git ls-files "*.pyc"` returns 0.
- `git ls-files frontend/dist` returns 0.
- `git ls-files "*sqlite3*"` returns 0.
- `git status` is clean after running tests.

#### 12. Definition of Done
The Git index contains strictly source files, test files, and configuration templates (< 170 total tracked files).

#### 13. Dependencies
None. This must be executed first before any feature work.

#### 14. Risks & Mitigations
- *Risk:* Accidental deletion of local dependencies or uncommitted work.  
  *Mitigation:* Use `--cached` flag so files remain on local disk while being untracked from Git.

#### 15. Complexity
**S (Small)** — 1 to 2 hours.

#### 16. Suggested Git Commit Boundaries
- `chore(repo): untrack node_modules, pyc binaries, dist artifacts, and db.sqlite3`
- `refactor(frontend): delete redundant duplicate tool components in src/components`

---

### Phase B — Backend Security Hardening & Isolation

#### 1. Objective
Eliminate all identified security vulnerabilities in authentication, permissions, user preferences, and multi-tenant isolation.

#### 2. Current State
- Registration bypasses `AUTH_PASSWORD_VALIDATORS` (SEC-02).
- Cross-tenant IDOR vulnerability on task `goal` foreign key (SEC-03).
- Throttles use process-local memory (`LocMemCache`) vulnerable to multi-worker bypassing (SEC-04).
- User preferences timezone is never activated in Django requests (BUG-06).
- 401 Interceptor has risk of retry loop on failed refresh or login (BUG-07).

#### 3. Scope
Authentication serializers, task serializer validation, timezone middleware, rate limiting configuration, frontend interceptor safeguards.

#### 4. Exact Tasks
- `B.1`: Add `validate_password` to `UserRegistrationSerializer` to enforce Django password policies.
- `B.2`: Restrict `goal` field queryset in `TaskSerializer` to `request.user.goals.all()`.
- `B.3`: Implement `UserTimezoneMiddleware` in `backend/users/middleware.py` to activate `user.preferences.timezone`.
- `B.4`: Fix 401 response interceptor in `frontend/src/api/client.js` to exclude `/auth/login/` and `/auth/refresh/`.
- `B.5`: Validate query parameters (`status`, `priority`) in `TaskViewSet.get_queryset()`.
- `B.6`: Add `STATIC_ROOT = BASE_DIR / 'staticfiles'` to `backend/config/settings.py` for production compatibility.
- `B.7`: Write unit tests covering password validation rejection, cross-tenant goal rejection, and timezone activation.

#### 5. Backend Work
- Update `backend/users/serializers.py` with password validation.
- Update `backend/tasks/serializers.py` with scoped goal queryset.
- Create `backend/users/middleware.py` and register in `settings.py#MIDDLEWARE`.
- Update `backend/tasks/views.py` query param validation.
- Update `backend/config/settings.py` with `STATIC_ROOT`.

#### 6. Frontend Work
- Update `frontend/src/api/client.js` 401 interceptor logic.

#### 7. Database Changes
None.

#### 8. External Dependencies
None.

#### 9. Security Considerations
Directly remediates SEC-02, SEC-03, SEC-04, and DEP-01.

#### 10. Testing Requirements
- Unit test: Registering with `password123` returns HTTP 400 with password error.
- Unit test: User A attempting to associate Task with User B's Goal returns HTTP 400.
- Unit test: Request by user with timezone `Europe/London` activates that timezone in `timezone.get_current_timezone()`.
- Unit test: Invalid query param `?status=MALICIOUS` returns HTTP 400 or clean empty set.

#### 11. Acceptance Criteria
All security unit tests pass; `collectstatic --dry-run` succeeds.

#### 12. Definition of Done
Zero high or critical security findings open in the project tracker.

#### 13. Dependencies
Phase A.

#### 14. Risks & Mitigations
- *Risk:* Password validation breaks existing test fixtures.  
  *Mitigation:* Ensure all test fixtures use compliant test passwords (e.g. `StrongPass123!`).

#### 15. Complexity
**M (Medium)** — 3 to 5 hours.

#### 16. Suggested Git Commit Boundaries
- `security(auth): enforce password validators in user registration`
- `security(tasks): scope goal foreign key to authenticated user (fix IDOR)`
- `fix(timezone): add middleware to activate user preferences timezone`
- `fix(frontend): guard 401 interceptor against login/refresh infinite loop`

---

### Phase C — Core Feature Completion & Interactive Schedule UI

#### 1. Objective
Complete the scheduling pipeline by creating the schedule proposal confirmation API, building the interactive timeline UI, fixing the frontend datetime editing bug, and resolving tool issues.

#### 2. Current State
- Schedule proposal generator works, but has no API to apply proposals (BUG-02).
- `SchedulePage.jsx` is a 15-line placeholder (BUG-03).
- Editing a task shifts time backward by 5.5 hours (BUG-01).
- `PomodoroClock` calls nonexistent `/api/sessions` (BUG-04).
- `SettingsPage.jsx` lacks preference editing controls.

#### 3. Scope
Scheduler API endpoints, Schedule timeline React component, task date serialization fix, Pomodoro session handling, Settings preference form.

#### 4. Exact Tasks
- `C.1`: Implement `ApplyScheduleProposalView` (`POST /api/schedule/apply/`) with atomic transaction to commit task times and reschedules.
- `C.2`: Create `frontend/src/api/schedule.js` with client methods for `getFreeSlots`, `getConflicts`, `proposeSchedule`, `applySchedule`.
- `C.3`: Fix date parsing and formatting in `frontend/src/pages/TasksPage.jsx` to prevent progressive timezone shifts.
- `C.4`: Build interactive `frontend/src/pages/SchedulePage.jsx`:
  - Day / Timeline view with hour grids (08:00 to 22:00).
  - Occupied task blocks colored by priority.
  - Free slot highlights.
  - Conflict warning banner with overlap details.
  - "Auto-Schedule Task" button triggering proposal modal with "Confirm & Book" action.
- `C.5`: Add user preferences form to `frontend/src/pages/SettingsPage.jsx` (work hours, default duration, tone, timezone).
- `C.6`: Fix `PomodoroClock.jsx` session logging (persist to local storage or implement `StudySession` API).
- `C.7`: Add pagination controls or infinite scroll to `TasksPage.jsx`.

#### 5. Backend Work
- Implement `ApplyScheduleProposalView` in `backend/scheduler/views.py`.
- Add `path('apply/', ApplyScheduleProposalView.as_view(), name='schedule-apply')` to `scheduler/urls.py`.
- Add serializer `ApplyProposalRequestSerializer` in `scheduler/serializers.py`.

#### 6. Frontend Work
- Create `frontend/src/api/schedule.js` and `frontend/src/api/preferences.js`.
- Replace `SchedulePage.jsx` placeholder with interactive timeline and conflict visualizer.
- Refactor `TasksPage.jsx` date handling using `toLocalInputString`.
- Update `SettingsPage.jsx` with full preferences form.
- Remove invalid `/api/sessions` call in `PomodoroClock.jsx`.

#### 7. Database Changes
None required (Task and UserPreferences models already contain necessary fields).

#### 8. External Dependencies
None.

#### 9. Security Considerations
Atomic transaction prevents partial updates when rescheduling multiple tasks.

#### 10. Testing Requirements
- Unit test: `POST /api/schedule/apply/` successfully updates multiple tasks in a single transaction.
- Frontend test: Opening and saving task edit modal preserves identical UTC timestamp.
- Integration test: Schedule timeline renders tasks in correct time blocks.

#### 11. Acceptance Criteria
- User can view day timeline, see conflicts, click "Propose Schedule", see flexible tasks move, click "Apply", and have the schedule persisted to DB.
- Tasks maintain exact scheduled times regardless of edit count.

#### 12. Definition of Done
All 18 core features from Section 9 of Project Audit are marked `IMPLEMENTED` and `TESTED`.

#### 13. Dependencies
Phase B.

#### 14. Risks & Mitigations
- *Risk:* Complex timeline rendering logic in React.  
  *Mitigation:* Keep timeline pure CSS grid with hour-based percentage positioning; avoid heavyweight external calendar libraries.

#### 15. Complexity
**L (Large)** — 8 to 12 hours.

#### 16. Suggested Git Commit Boundaries
- `feat(scheduler): implement atomic proposal confirmation endpoint`
- `fix(tasks): eliminate timezone shift on task edit modal`
- `feat(frontend): create interactive schedule timeline and conflict visualizer`
- `feat(settings): connect user preferences form to backend API`

---

### Phase D — Goals Engine & Productivity Analytics

#### 1. Objective
Transform the placeholder `goals` app into a full-featured objective management system, connecting goals to tasks, and building productivity analytics (daily completion percentage, streaks, activity heatmap).

#### 2. Current State
- `backend/goals/models.py` defines `Goal` model with properties `task_count`, `progress_percent`.
- `goals/views.py` is empty (`# Create your views here.`).
- `goals/urls.py` has empty `urlpatterns = []`.
- Frontend has no Goals UI or activity heatmap.

#### 3. Scope
Goal CRUD API, Goal-to-Task association UI, Daily completion aggregation API, streak calculation service, GitHub-style productivity heatmap component.

#### 4. Exact Tasks
- `D.1`: Build `GoalSerializer` and `GoalViewSet` with user-scoped queryset in `backend/goals/`.
- `D.2`: Wire `goals/urls.py` with standard REST router.
- `D.3`: Implement daily productivity analytics endpoint: `GET /api/tasks/analytics/summary/` (completed today, weekly streak, total focus minutes).
- `D.4`: Create `frontend/src/api/goals.js`.
- `D.5`: Build `GoalsPage.jsx` (or Goals tab in Dashboard) with progress bars, task list per goal, and create/edit modal.
- `D.6`: Build `ProductivityHeatmap.jsx` component rendering activity squares for the past 90 days.
- `D.7`: Connect Dashboard progress ring to server-side summary API rather than client-only filtering.

#### 5. Backend Work
- Implement views and serializers in `backend/goals/`.
- Add analytics aggregation view in `backend/tasks/views.py`.

#### 6. Frontend Work
- Create Goals UI view with progress bars.
- Build Heatmap component on `DashboardPage.jsx`.

#### 7. Database Changes
None required (Goal model already exists and is migrated).

#### 8. External Dependencies
None.

#### 9. Security Considerations
Strict user isolation on Goal endpoints (`qs = Goal.objects.filter(user=request.user)`).

#### 10. Testing Requirements
- Unit tests for Goal CRUD, completion filtering, and progress calculation.
- Unit test for streak calculation across continuous and broken completion days.

#### 11. Acceptance Criteria
- User can create goals, assign tasks to goals, view goal completion percentage update automatically, and view productivity streaks on Dashboard.

#### 12. Definition of Done
Advanced productivity features 19–25 implemented and tested.

#### 13. Dependencies
Phase C.

#### 14. Risks & Mitigations
- *Risk:* N+1 queries when calculating task progress per goal.  
  *Mitigation:* Use `.annotate(total_tasks=Count('tasks'), completed_tasks=Count('tasks', filter=Q(tasks__status='COMPLETED')))` in ORM.

#### 15. Complexity
**M (Medium)** — 5 to 7 hours.

#### 16. Suggested Git Commit Boundaries
- `feat(goals): implement Goal CRUD viewset and serializers`
- `feat(analytics): add productivity summary and streak calculation API`
- `feat(frontend): build goals management view and progress tracking`
- `feat(frontend): add productivity heatmap component to dashboard`

---

### Phase E — Gemini AI Assistant & Tool-Calling Pipeline

#### 1. Objective
Implement the conversational personal productivity assistant using Google Gemini, leveraging structured tool calling to create tasks, query schedules, and propose schedule adjustments deterministically.

#### 2. Current State
- `backend/requirements.txt` includes `google-generativeai>=0.8,<1.0`.
- `backend/ai_service` and `backend/assistant` are empty placeholder apps.
- `frontend/src/pages/AssistantPage.jsx` is a static placeholder.

#### 3. Scope
Gemini API client wrapper, structured tool definitions (Function Calling), conversation session persistence, chat endpoint, interactive chat UI with tool-execution cards and confirmation workflows.

#### 4. Exact Tasks
- `E.1`: Create `backend/ai_service/gemini_client.py`:
  - Initialize Gemini model (`gemini-2.0-flash` or `gemini-1.5-pro`).
  - Configure system instructions with assistant personality (retrieved from `UserPreferences.assistant_tone`).
  - Handle rate limits, timeouts, and missing API keys gracefully.
- `E.2`: Define tool schemas for Gemini Function Calling:
  - `create_task(title, priority, duration_minutes, deadline)`
  - `query_tasks(status, date, priority)`
  - `propose_schedule(task_id or task_data)`
  - `reschedule_task(task_id, new_start)`
- `E.3`: Create `backend/assistant/models.py`:
  - `ConversationSession` (user FK, created_at)
  - `ChatMessage` (session FK, sender ['user', 'assistant', 'system'], text, tool_calls, tool_results, timestamp)
- `E.4`: Implement `POST /api/assistant/chat/` endpoint:
  - Receives message, appends to conversation history.
  - Invokes Gemini with declared tools.
  - Executes tool calls against validated backend services.
  - If a tool requires confirmation (e.g. rescheduling), marks response with `requires_confirmation=True`.
- `E.5`: Build `frontend/src/pages/AssistantPage.jsx`:
  - Conversational message thread.
  - Action cards for proposed schedule changes with "Approve" and "Decline" buttons.
  - Quick action suggestion chips ("Schedule LeetCode at 7 PM", "What tasks are due today?").

#### 5. Backend Work
- Build `ai_service` client and tool execution registry.
- Build `assistant` models, views, and urls.

#### 6. Frontend Work
- Build full interactive chat interface on `AssistantPage.jsx`.

#### 7. Database Changes
Create migrations for `assistant_conversationsession` and `assistant_chatmessage`.

#### 8. External Dependencies
- Google Gemini API (`GEMINI_API_KEY` in `.env`).

#### 9. Security Considerations
- LLM cannot execute raw code or SQL; must only call predefined Python functions.
- Input sanitization against prompt injection.
- Mask sensitive tokens or private keys in chat memory.

#### 10. Testing Requirements
- Unit tests with mocked Gemini responses verifying tool calling dispatch.
- Integration test: natural language prompt triggers `create_task` and creates DB record.
- Test handling when `GEMINI_API_KEY` is missing or invalid (clean fallback).

#### 11. Acceptance Criteria
- User can open Assistant, type "Remind me to review PRs for 30 minutes tomorrow at 2 PM", and see the assistant propose the task with structured confirmation.

#### 12. Definition of Done
Features 28–31 implemented and verified with test coverage.

#### 13. Dependencies
Phase C and Phase D.

#### 14. Risks & Mitigations
- *Risk:* Gemini API latency or quota limits.  
  *Mitigation:* Use streaming responses or optimistic UI; implement clear loading spinners; cache recent intents.

#### 15. Complexity
**XL (Extra Large)** — 12 to 16 hours.

#### 16. Suggested Git Commit Boundaries
- `feat(ai): configure Gemini client with system prompts and tool declarations`
- `feat(assistant): create conversation models and chat execution endpoint`
- `feat(assistant): implement tool-calling pipeline for task and scheduler execution`
- `feat(frontend): build conversational assistant UI with confirmation action cards`

---

### Phase F — Audio & Focus Ambiance Enhancements

#### 1. Objective
Enhance focus tools with background audio ambience and refine voice synthesis settings.

#### 2. Current State
- `VoiceService` is implemented with browser-native `SpeechSynthesis`.
- Background visual scenes exist (`ramen_shop`, `cozy_study_room`, `moonlit_garden`, `rainy_rooftop`), but have no matching audio tracks.

#### 3. Scope
Lo-fi ambient audio player, scene audio synchronization, voice pitch/rate controls.

#### 4. Exact Tasks
- `F.1`: Add ambient audio tracks (rain, study room white noise, cafe sounds) to `frontend/public/assets/audio/`.
- `F.2`: Create `frontend/src/components/tools/AmbiancePlayer.jsx` with volume control, mute, and scene auto-match.
- `F.3`: Add voice speed (`rate`) and pitch controls to `SettingsPage.jsx`.

#### 5. Complexity
**S (Small)** — 2 to 3 hours.

#### 6. Suggested Git Commit Boundaries
- `feat(audio): add ambient sound player synchronized with background scenes`
- `feat(voice): expose rate and pitch preferences in settings`

---

### Phase G — Database Migration (PostgreSQL / Supabase) & Infrastructure

#### 1. Objective
Migrate from SQLite to PostgreSQL / Supabase, ensuring full schema parity, data preservation, and transaction isolation.

#### 2. Current State
- Database is local SQLite (`backend/db.sqlite3`).
- Settings contains conditional PostgreSQL configuration via environment variables (`DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`, `DB_PORT`).
- Migration `0003_alter_task_options` is unapplied in SQLite.

#### 3. Scope
PostgreSQL provisioning, migration validation, data export/import script, connection pooling, rollback procedure.

#### 4. Exact Tasks
- `G.1`: Apply pending migration `0003_alter_task_options` in local development.
- `G.2`: Provision PostgreSQL instance (Supabase or managed Postgres).
- `G.3`: Create data export script `backend/scripts/export_sqlite_data.py` to dump users, preferences, tasks, and goals to JSON fixtures.
- `G.4`: Execute `python manage.py migrate` against PostgreSQL.
- `G.5`: Execute `python manage.py loaddata` to import fixtures into PostgreSQL.
- `G.6`: Verify all UUID primary keys, timezone fields, and foreign keys load cleanly without integrity errors.
- `G.7`: Configure connection pooling (e.g. `django-db-geventpool` or Supabase Transaction Pooler on port 6543).

#### 5. Backend Work
Update environment configuration templates and database connection settings.

#### 6. Database Changes
Full migration from SQLite to PostgreSQL.

#### 7. External Dependencies
PostgreSQL 14+ / Supabase account.

#### 8. Security Considerations
- Ensure database password is at least 32 characters.
- Enable SSL connection (`sslmode=require`).
- Restrict DB access via VPC or IP allowlists.

#### 9. Testing Requirements
- Run complete backend test suite (119+ tests) against PostgreSQL database.
- Verify zero regression in tests.

#### 10. Acceptance Criteria
`python manage.py test` passes 100% against PostgreSQL backend.

#### 11. Definition of Done
Local and production environments operate exclusively on PostgreSQL.

#### 12. Dependencies
Phase B.

#### 13. Risks & Mitigations
- *Risk:* SQLite vs PostgreSQL datatype differences (e.g. DateTime precision, Case expression types).  
  *Mitigation:* Run migrations against a disposable staging PostgreSQL container first.

#### 14. Complexity
**M (Medium)** — 4 to 6 hours.

#### 15. Suggested Git Commit Boundaries
- `chore(db): apply unapplied migrations and verify schema parity`
- `feat(db): add data export and import migration scripts for PostgreSQL`
- `config(db): configure production PostgreSQL and connection pooler settings`

---

### Phase H — Quality Engineering, Test Coverage & E2E Testing

#### 1. Objective
Achieve comprehensive automated test coverage across frontend pages, authentication lifecycles, and end-to-end critical user journeys.

#### 2. Current State
- Backend has 119 tests (high coverage in scheduler and reminder engine).
- Frontend has 35 tests (limited to notification and voice services). Zero page tests.
- Zero E2E tests.

#### 3. Scope
Frontend React Testing Library component tests, AuthContext tests, Playwright E2E browser automation test suite.

#### 4. Exact Tasks
- `H.1`: Add component unit tests for `LoginPage.jsx` and `RegisterPage.jsx` using `@testing-library/react`.
- `H.2`: Add unit tests for `AuthContext.jsx` covering login, logout, and token refresh failure handling.
- `H.3`: Add component unit tests for `TasksPage.jsx` (modal opening, date formatting, task filtering).
- `H.4`: Add unit tests for `SchedulePage.jsx` (timeline rendering, slot display, conflict badge).
- `H.5`: Configure Playwright for end-to-end testing in `e2e/`.
- `H.6`: Create Playwright smoke test:
  1. Register new user.
  2. Create a task with 60m duration and 7 PM schedule.
  3. Propose schedule and verify proposal appears.
  4. Complete task and verify progress ring updates to 100%.

#### 5. Complexity
**L (Large)** — 8 to 10 hours.

#### 6. Suggested Git Commit Boundaries
- `test(frontend): add component tests for auth and tasks pages`
- `test(frontend): add unit tests for AuthContext and API client interceptors`
- `test(e2e): configure Playwright and implement core user journey smoke test`

---

### Phase I — Production Deployment & DevOps

#### 1. Objective
Deploy the complete application to production infrastructure with automated CI/CD, SSL, health monitoring, error reporting, and database backup routines.

#### 2. Current State
- Zero deployment configurations, Dockerfiles, or CI workflows exist.
- Frontend API base URL is hardcoded to relative `/api`.
- `STATIC_ROOT` missing in `settings.py`.

#### 3. Scope
GitHub Actions CI/CD pipeline, Docker containerization, cloud hosting setup (e.g. Render / Railway / Fly.io for backend; Vercel / Netlify for frontend), Sentry error monitoring, uptime health checks.

#### 4. Exact Tasks
- `I.1`: Create GitHub Actions workflow (`.github/workflows/ci.yml`) running backend Django tests and frontend Vitest tests on every PR.
- `I.2`: Create `Dockerfile` and `docker-compose.yml` for backend containerization.
- `I.3`: Configure frontend environment variables: support `VITE_API_BASE_URL` in `client.js`.
- `I.4`: Add SPA routing catch-all rule (`frontend/public/_redirects` for Netlify/Cloudflare, or `vercel.json`).
- `I.5`: Add `/api/health/` endpoint verifying DB connectivity.
- `I.6`: Configure Sentry error reporting for both Django and React.
- `I.7`: Create deployment documentation and runbook in `docs/DEPLOYMENT_RUNBOOK.md`.

#### 5. Complexity
**L (Large)** — 6 to 8 hours.

#### 6. Suggested Git Commit Boundaries
- `ci: create GitHub Actions workflow for backend and frontend test runners`
- `build(docker): create production Dockerfile and compose configuration`
- `feat(ops): add health check endpoint and Sentry error monitoring`
- `docs: provide deployment runbook and production configuration guide`
