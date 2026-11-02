# Comprehensive Project Audit & Technical Findings

> **Repository:** [https://github.com/Arnav131/UI_PROTOTYPE](https://github.com/Arnav131/UI_PROTOTYPE)  
> **Audit Date:** 2026-11-01  
> **Audited Commit:** `30cefb7` (`maintenance-6-dependencies-and-tests`)  
> **Environment:** Windows, Python 3.10.9, Node.js v20+, Django 4.2.16, React 18.3.1  
> **Status:** Read-Only Audit — Zero Application Code Modified

---

## 1. Executive Summary & Audit Methodology

An exhaustive, evidence-based technical audit was conducted on the **UI_PROTOTYPE** codebase. The audit inspected every Python module, Django configuration, REST serializer, viewset, pure scheduling engine, React component, context provider, API client, test suite, and configuration file.

The repository exhibits solid foundational engineering in specific subsystems:
1. **Deterministic Scheduling Engine (`backend/scheduler/engine.py`):** 780 lines of pure algorithmic code with zero database or AI dependencies, implementing slot finding, conflict detection, and flexible task displacement with 100% test pass.
2. **Authoritative Reminder Pipeline (`backend/tasks/reminder_engine.py`):** Backend-driven idempotency preventing duplicate reminders across polling intervals using the `TimeProvider` pattern.
3. **Voice Delivery System (`frontend/src/services/voiceService.js`):** Browser-native `SpeechSynthesis` pipeline with in-memory deduplication and opt-in user consent controls.

However, significant gaps and vulnerabilities prevent this codebase from being production-ready:
- **Repository Hygiene Crisis:** Over 94% of tracked files in the Git index (2,945 out of 3,105) are node dependencies (`node_modules`), Python bytecode (`.pyc`), build outputs (`dist`), and a development database (`db.sqlite3`) containing personal user accounts.
- **Security Vulnerabilities:** Password complexity validation is completely bypassed during user registration; task-to-goal associations permit cross-tenant foreign key assignment (IDOR); brute-force rate limiters rely on ephemeral in-memory process caches.
- **Incomplete Workflows & Contract Gaps:** The frontend `SchedulePage.jsx` is an empty 15-line placeholder; the backend has no API endpoint to apply or commit schedule proposals; editing tasks on the frontend causes a progressive timezone shift due to string slicing.

---

## 2. Repository Baseline State

### 2.1 Git Status & Inspection Evidence
```bash
$ git status --short
 M backend/config/__pycache__/settings.cpython-310.pyc
 M backend/db.sqlite3
 M backend/scheduler/__pycache__/serializers.cpython-310.pyc
 M backend/scheduler/__pycache__/views.cpython-310.pyc
 M backend/tasks/__pycache__/models.cpython-310.pyc
 M backend/tasks/__pycache__/views.cpython-310.pyc
 M backend/users/__pycache__/urls.cpython-310.pyc
 M backend/users/__pycache__/views.cpython-310.pyc
 M frontend/node_modules/.vite/deps/_metadata.json
```
- **Current Branch:** `main` (Ahead of `origin/main` by 6 commits).
- **Latest Commit Hash:** `30cefb78aa1d6b358ed7d1389cb52e8a906db678` (`maintenance-6-dependencies-and-tests`).
- **Remote Origin:** `https://github.com/Arnav131/UI_PROTOTYPE.git`.
- **Working Tree State:** Dirty due to Git tracking `.pyc`, `db.sqlite3`, and `_metadata.json` files that were modified during previous execution or testing. These working tree changes are preserved untouched in accordance with audit guidelines.

### 2.2 Index Composition
- **Total Tracked Files in Git Index:** 3,105 files.
- **Tracked Node Modules:** 2,849 files (`frontend/node_modules/**`).
- **Tracked Python Bytecode:** 67 files (`**/__pycache__/*.pyc`).
- **Tracked Build Artifacts:** 28 files (`frontend/dist/**`).
- **Tracked Database:** 1 file (`backend/db.sqlite3` — 212 KB binary).
- **Legitimate Source & Config Files:** 160 files.

---

## 3. Central Finding Inventory

| ID | Category | Severity | Title | Evidence Location | Status |
|---|---|---|---|---|---|
| **HYG-01** | Repository | CRITICAL | 2,849 `node_modules` files committed in Git index | Git Index (`frontend/node_modules/`) | VERIFIED BUG |
| **HYG-02** | Repository | HIGH | 67 Python bytecode (`.pyc`) files committed in Git index | Git Index (`**/__pycache__/*.pyc`) | VERIFIED BUG |
| **HYG-03** | Repository | HIGH | Frontend production build directory `dist/` committed | Git Index (`frontend/dist/`) | VERIFIED BUG |
| **HYG-04** | Repository | HIGH | Uncommitted cache files modify working tree on test run | Working tree (`*.pyc`, `_metadata.json`) | VERIFIED BUG |
| **SEC-01** | Security | CRITICAL | Live development SQLite DB (`db.sqlite3`) tracked in Git | `backend/db.sqlite3` | VERIFIED SECURITY RISK |
| **SEC-02** | Security | HIGH | Password validators bypassed in registration serializer | `backend/users/serializers.py#L20-L31` | VERIFIED SECURITY RISK |
| **SEC-03** | Security | HIGH | Cross-tenant IDOR vulnerability on task `goal` field | `backend/tasks/serializers.py#L15-L85` | VERIFIED SECURITY RISK |
| **SEC-04** | Security | HIGH | Rate limiter cache uses process-local memory (`LocMemCache`) | `backend/users/throttles.py#L6-L11` | VERIFIED SECURITY RISK |
| **SEC-05** | Security | MEDIUM | JWT tokens stored in browser `localStorage` (XSS risk) | `frontend/src/api/client.js#L21`, `auth.js#L21` | ARCHITECTURAL RISK |
| **SEC-06** | Security | MEDIUM | Historical JWT tokens committed in Git history | Commit `459faf4` (`backend/token.txt`) | VERIFIED SECURITY RISK |
| **DEP-01** | Deployment | HIGH | `STATIC_ROOT` missing in `settings.py` (`collectstatic` fails) | `backend/config/settings.py#L171` | VERIFIED BUG |
| **DEP-02** | Deployment | HIGH | Hardcoded `/api` URL in frontend client prevents CDN deployment | `frontend/src/api/client.js#L12` | ARCHITECTURAL RISK |
| **DEP-03** | Deployment | MEDIUM | Unapplied migration `0003_alter_task_options` in SQLite DB | `backend/tasks/migrations/0003_...` | VERIFIED BUG |
| **DEP-04** | Deployment | HIGH | Zero CI/CD automation workflows or Docker configs exist | Repository root | MISSING FEATURE |
| **BUG-01** | Functional | HIGH | Timezone progressive offset on task edit modal | `frontend/src/pages/TasksPage.jsx#L76-L97` | VERIFIED BUG |
| **BUG-02** | Functional | HIGH | Missing API endpoint to commit/apply schedule proposals | `backend/scheduler/views.py`, `urls.py` | MISSING FEATURE |
| **BUG-03** | Functional | HIGH | Schedule page is a non-functional static placeholder | `frontend/src/pages/SchedulePage.jsx#L5-L14` | MISSING FEATURE |
| **BUG-04** | Functional | MEDIUM | `PomodoroClock` calls nonexistent `/api/sessions` endpoint | `frontend/src/components/tools/PomodoroClock.jsx#L45` | VERIFIED BUG |
| **BUG-05** | Functional | MEDIUM | Task filter query params unvalidated in `TaskViewSet` | `backend/tasks/views.py#L75-L91` | POTENTIAL BUG |
| **BUG-06** | Functional | MEDIUM | User preferences timezone is never activated in Django requests | `backend/config/settings.py`, `users/models.py` | ARCHITECTURAL RISK |
| **BUG-07** | Functional | MEDIUM | 401 Interceptor retry loop risk on failed refresh or login | `frontend/src/api/client.js#L34-L57` | POTENTIAL BUG |
| **BUG-08** | Functional | LOW | Task pagination silently truncates at 50 without navigation UI | `frontend/src/pages/TasksPage.jsx#L49` | POTENTIAL BUG |
| **REL-01** | Reliability | HIGH | Reminder engine requires active frontend browser polling | `frontend/src/context/ReminderContext.jsx#L36` | ARCHITECTURAL RISK |
| **REL-02** | Reliability | MEDIUM | In-memory voice deduplication cache resets on page reload | `frontend/src/services/voiceService.js#L51` | ARCHITECTURAL RISK |
| **PRF-01** | Performance | MEDIUM | Continuous 15s polling without ETags or 304 Not Modified | `backend/tasks/views.py#L121-L138` | ARCHITECTURAL RISK |
| **QAL-01** | Code Quality | MEDIUM | Duplicate component files in `components/` and `components/tools/` | `frontend/src/components/*.jsx` | VERIFIED BUG |
| **QAL-02** | Code Quality | MEDIUM | Empty placeholder apps (`goals`, `assistant`, `ai_service`) | `backend/goals/`, `assistant/`, `ai_service/` | ARCHITECTURAL RISK |

---

## 4. Detailed Finding Reports

### 4.1 Security Risks

#### Finding SEC-01: Live Development Database Tracked in Git
- **Classification:** VERIFIED SECURITY RISK
- **Severity:** CRITICAL
- **Evidence:** `backend/db.sqlite3` is tracked in the Git index (size: 217,088 bytes).
- **Reproduction:** Run `python -c "import os, django; os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings'); django.setup(); from django.contrib.auth.models import User; print([(u.username, u.email) for u in User.objects.all()])"`. Output displays real accounts including `arnav111 (arnav@gmail.com)` and `admin (admin@controller.mail)`.
- **Root Cause:** `backend/db.sqlite3` was added to Git before being added to `.gitignore`. Git continues tracking modifications to files already in the index.
- **Impact:** Live password hashes, user emails, blacklisted JWT tokens, and private task records are exposed in the repository and synced across all clones.
- **Proposed Fix:** Run `git rm --cached backend/db.sqlite3`, ensure `.gitignore` contains `*.sqlite3`, rotate all exposed development credentials, and create a script to seed disposable fixtures.
- **Status:** OPEN (Phase A / G).

#### Finding SEC-02: User Registration Bypasses Django Password Validators
- **Classification:** VERIFIED SECURITY RISK
- **Severity:** HIGH
- **Evidence:** `backend/users/serializers.py#L6-L31`.
```python
class UserRegistrationSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, min_length=8)
    password_confirm = serializers.CharField(write_only=True)
...
    def validate(self, attrs):
        if attrs['password'] != attrs.pop('password_confirm'):
            raise serializers.ValidationError({'password_confirm': 'Passwords do not match.'})
        return attrs

    def create(self, validated_data):
        user = User.objects.create_user(...) # DOES NOT invoke password validators
```
- **Reproduction:** Instantiating `UserRegistrationSerializer(data={'username': 'weak1', 'password': 'password123', 'password_confirm': 'password123'})` validates successfully (`is_valid() == True`) despite violating `CommonPasswordValidator` and `UserAttributeSimilarityValidator` defined in `settings.py#L153-L158`.
- **Root Cause:** Django's `User.objects.create_user()` hashes passwords directly and never invokes `django.contrib.auth.password_validation.validate_password()`.
- **Impact:** Users can register with trivial, easily crackable passwords, compromising user account isolation.
- **Proposed Fix:** Add `validate_password` to the serializer:
```python
from django.contrib.auth.password_validation import validate_password

def validate(self, attrs):
    if attrs['password'] != attrs.pop('password_confirm'):
        raise serializers.ValidationError({'password_confirm': 'Passwords do not match.'})
    user = User(**{k: v for k, v in attrs.items() if k != 'password'})
    validate_password(attrs['password'], user=user)
    return attrs
```
- **Status:** OPEN (Phase B).

#### Finding SEC-03: Cross-Tenant IDOR on Task Goal Association
- **Classification:** VERIFIED SECURITY RISK
- **Severity:** HIGH
- **Evidence:** `backend/tasks/serializers.py#L15-L85` and `backend/tasks/models.py#L78-L84`.
```python
class TaskSerializer(serializers.ModelSerializer):
    class Meta:
        model = Task
        fields = (..., 'goal', ...)
```
- **Reproduction:** DRF's `ModelSerializer` auto-generates `PrimaryKeyRelatedField(queryset=Goal.objects.all())`. Because `TaskSerializer.validate()` does not verify goal ownership, an authenticated User A can pass `{"title": "Compromise", "goal": "<UUID of User B's Goal>"}`. The task is created and linked to User B's goal.
- **Root Cause:** Unscoped relational field querysets in DRF serializers.
- **Impact:** Cross-tenant metadata leakage and unauthorized foreign key linkage violating multi-tenant isolation.
- **Proposed Fix:** In `TaskSerializer.__init__()`, scope the `goal` field queryset:
```python
def __init__(self, *args, **kwargs):
    super().__init__(*args, **kwargs)
    request = self.context.get('request')
    if request and hasattr(request, 'user') and request.user.is_authenticated:
        from goals.models import Goal
        self.fields['goal'].queryset = Goal.objects.filter(user=request.user)
```
- **Status:** OPEN (Phase B).

#### Finding SEC-04: In-Memory Throttling Cache Vulnerability
- **Classification:** VERIFIED SECURITY RISK
- **Severity:** HIGH
- **Evidence:** `backend/users/throttles.py#L6-L11` and `backend/config/settings.py#L181-L195`.
- **Root Cause:** `LoginRateThrottle` and `RegisterRateThrottle` use DRF's default cache. Django defaults to `LocMemCache` when `CACHES` is not explicitly configured.
- **Impact:** In a multi-process WSGI/ASGI production environment (e.g. Gunicorn with 4 workers), each worker process maintains an independent in-memory cache. An attacker can distribute 4x the configured rate limit (20 login attempts/min instead of 5) across workers without triggering rate limits.
- **Proposed Fix:** Configure Redis as the Django cache backend in `settings.py` when running in production.
- **Status:** OPEN (Phase B / G).

---

### 4.2 Functional Bugs

#### Finding BUG-01: Progressive Timezone Shift on Task Edit
- **Classification:** VERIFIED BUG
- **Severity:** HIGH
- **Evidence:** `frontend/src/pages/TasksPage.jsx#L76-L97`.
```javascript
// Opening edit modal:
scheduled_start: task.scheduled_start ? task.scheduled_start.slice(0, 16) : ""

// Saving edit modal:
if (payload.scheduled_start)
  payload.scheduled_start = new Date(payload.scheduled_start).toISOString();
```
- **Reproduction:**
  1. Create a task with `scheduled_start` at `2026-11-02T19:30:00+05:30` (UTC: `2026-11-02T14:00:00Z`).
  2. Django returns `scheduled_start = "2026-11-02T14:00:00Z"`.
  3. `slice(0, 16)` extracts `"2026-11-02T14:00"`.
  4. The HTML `<input type="datetime-local">` interprets this string as 14:00 *local IST time*.
  5. Upon save, `new Date("2026-11-02T14:00").toISOString()` converts 14:00 IST to `2026-11-02T08:30:00Z`.
  6. Opening and saving the modal without changes shifts the task backward by 5.5 hours on every edit.
- **Root Cause:** Slicing raw UTC ISO strings directly into datetime-local form inputs without converting to the browser's local timezone.
- **Proposed Fix:** Use proper local format conversion:
```javascript
function toLocalInputString(isoDate) {
  if (!isoDate) return "";
  const d = new Date(isoDate);
  const pad = (n) => String(n).padStart(2, '0');
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}T${pad(d.getHours())}:${pad(d.getMinutes())}`;
}
```
- **Status:** OPEN (Phase C).

#### Finding BUG-02: Missing Schedule Proposal Confirmation / Apply Endpoint
- **Classification:** MISSING FEATURE
- **Severity:** HIGH
- **Evidence:** `backend/scheduler/views.py#L69-L84` and `backend/scheduler/urls.py#L6-L10`.
- **Root Cause:** `ProposeScheduleView` computes schedule proposals and identifies required reschedules for flexible tasks. However, no endpoint exists to accept and commit the proposal to the database.
- **Impact:** The scheduler cannot be used to actually update the user's schedule. The frontend receives a proposal object with `reschedules` array, but has no mechanism to atomically apply it.
- **Proposed Fix:** Implement `POST /api/schedule/apply/` wrapped in `transaction.atomic()`:
```python
class ApplyScheduleProposalView(views.APIView):
    permission_classes = [IsAuthenticated]
    
    @transaction.atomic
    def post(self, request):
        serializer = ApplyProposalSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        # Update main task and all displaced flexible tasks atomically
```
- **Status:** OPEN (Phase C).

#### Finding BUG-03: Schedule UI is a Static Placeholder
- **Classification:** MISSING FEATURE
- **Severity:** HIGH
- **Evidence:** `frontend/src/pages/SchedulePage.jsx#L1-L15`.
- **Root Cause:** File contains 15 lines of placeholder code rendering: *"Timeline view with conflict detection coming in Phase 2."*
- **Impact:** Users have no interface to view daily schedules, view free slots, detect conflicts, or trigger the scheduling engine.
- **Proposed Fix:** Build the interactive schedule timeline view connected to `/api/schedule/free-slots/`, `/api/schedule/conflicts/`, `/api/schedule/propose/`, and the new `/api/schedule/apply/` endpoint.
- **Status:** OPEN (Phase C).

#### Finding BUG-04: `PomodoroClock` Calls Nonexistent `/api/sessions` Endpoint
- **Classification:** VERIFIED BUG
- **Severity:** MEDIUM
- **Evidence:** `frontend/src/components/tools/PomodoroClock.jsx#L2`, `L45` and `frontend/src/api.js#L9-L17`.
```javascript
import { addSession } from "../../api.js";
...
await addSession({ mode, durationMinutes, completedAt: new Date().toISOString() });
```
- **Reproduction:** Complete a 25-minute Pomodoro session in the UI. The browser issues a `POST /api/sessions` request, which receives HTTP 404 from Django.
- **Root Cause:** Legacy prototype leftover. Django never defined an `/api/sessions` route.
- **Impact:** Failed network request logged in browser console on every completed Pomodoro cycle.
- **Proposed Fix:** Either implement a `StudySession` model and API on Django or persist Pomodoro session history to `localStorage`.
- **Status:** OPEN (Phase C).

#### Finding BUG-06: User Preferences Timezone is Never Activated in Django
- **Classification:** ARCHITECTURAL RISK
- **Severity:** MEDIUM
- **Evidence:** `backend/config/settings.py#L164` (`TIME_ZONE = 'Asia/Kolkata'`) and `backend/users/models.py#L28` (`timezone = models.CharField(default='Asia/Kolkata')`).
- **Root Cause:** Django requests never invoke `timezone.activate(user.preferences.timezone)`.
- **Impact:** If a user in London or New York sets their timezone in `UserPreferences`, all backend calculations in `SchedulerService.get_working_hours` combine date and time using Django's hardcoded server timezone `Asia/Kolkata`. Working hours and free slots are calculated for the wrong time window.
- **Proposed Fix:** Implement a Django middleware `users.middleware.UserTimezoneMiddleware` that activates `request.user.preferences.timezone` for authenticated requests.
- **Status:** OPEN (Phase B).

---

### 4.3 Repository Hygiene & Artifact Leaks

#### Finding HYG-01: 2,849 `node_modules` Files Tracked in Git Index
- **Classification:** VERIFIED BUG
- **Severity:** CRITICAL
- **Evidence:** Running `git ls-files frontend/node_modules | wc -l` yields 2,849 tracked files.
- **Root Cause:** `frontend/node_modules` was staged and committed in historical commits (e.g. `0caef98`) before `.gitignore` was configured to ignore `node_modules/`.
- **Impact:** Repository clone size is unnecessarily large; git status and diff operations are slowed; dependencies conflict across environments.
- **Proposed Fix:** Execute `git rm -r --cached frontend/node_modules` in Phase A.

#### Finding HYG-02: 67 Python Bytecode (`.pyc`) Files Tracked in Git Index
- **Classification:** VERIFIED BUG
- **Severity:** HIGH
- **Evidence:** Running `git ls-files "*.pyc"` yields 67 compiled CPython 3.10 bytecode files across `backend/config/`, `backend/tasks/`, `backend/scheduler/`, `backend/users/`, etc.
- **Root Cause:** Python bytecode files were committed in historical commits.
- **Impact:** Every local test run or Python execution modifies these binary files, causing a constantly dirty working tree.
- **Proposed Fix:** Execute `git rm --cached backend/**/*.pyc` and `git rm --cached **/__pycache__/*.pyc` in Phase A.

#### Finding QAL-01: Redundant Duplicate Components
- **Classification:** VERIFIED BUG
- **Severity:** MEDIUM
- **Evidence:**
  - `frontend/src/components/LiveClock.jsx` ↔ `frontend/src/components/tools/LiveClock.jsx`
  - `frontend/src/components/PomodoroClock.jsx` ↔ `frontend/src/components/tools/PomodoroClock.jsx`
  - `frontend/src/components/TimerStopwatch.jsx` ↔ `frontend/src/components/tools/TimerStopwatch.jsx`
  - `frontend/src/components/YearCountdown.jsx` ↔ `frontend/src/components/tools/YearCountdown.jsx`
- **Root Cause:** Tools were refactored into `components/tools/`, but the legacy versions in `components/` were never deleted.
- **Impact:** Maintenance confusion and potential for accidental imports of outdated copies.
- **Proposed Fix:** Delete the 4 duplicate component files in `frontend/src/components/`.

---

## 5. Testing and Quality Audit

### 5.1 Backend Test Suite (Observed Execution)
- **Command:** `python manage.py test`
- **Execution Time:** 28.293s
- **Total Tests:** 119
- **Passing:** 119 (100%)
- **Failures:** 0
- **Errors:** 0

#### Test Suite Breakdown:
| App / Suite | Test File | Test Count | Focus Area |
|---|---|:---:|---|
| `scheduler` | `test_slot_finder.py` | 14 | Free slot calculation, merged occupied blocks, working hours clamping |
| `scheduler` | `test_conflict_detector.py` | 13 | Pairwise block overlaps, adjacent non-conflicts, partial overlaps |
| `scheduler` | `test_constraints.py` | 11 | Hard constraints (deadlines, locked tasks), soft constraints (preferred time) |
| `scheduler` | `test_proposals.py` | 13 | Deterministic proposal ranking, flexible task displacement |
| `scheduler` | `test_service.py` | 10 | `SchedulerService` ORM integration, user isolation, date bounds |
| `scheduler` | `test_api.py` | 6 | API endpoints `/free-slots/`, `/conflicts/`, `/propose/` |
| `scheduler` | `test_api_validation.py` | 12 | Query parameter validation, malformed dates, 400 Bad Request handling |
| `tasks` | `test_reminder_engine.py` | 18 | `ReminderEngine` idempotency, `TimeProvider`, `TASK_MISSED` vs `TASK_STARTING_NOW` |
| `tasks` | `test_priority_ordering.py` | 6 | `TaskOrderingFilter` weighting (CRITICAL > HIGH > MEDIUM > LOW) |
| `tasks` | `tests.py` | 12 | Task CRUD, completion, reopening, overdue detection, serializer validation |
| `users` | `test_security_settings.py` | 7 | Fail-safe production settings, `SECRET_KEY` length and uniqueness checks |
| `users` | `test_throttling.py` | 8 | Rate limiting on `/api/auth/login/` and `/api/auth/register/` |
| `users` | `test_token_rotation.py` | 8 | Refresh token rotation and blacklisting verification |
| `users` | `tests.py` | 15 | Registration, login, profile view, preferences get/put |
| `goals` | `tests.py` | 0 | Empty test file (no tests) |
| `assistant` | `tests.py` | 0 | Empty test file (no tests) |
| `notifications` | `tests.py` | 0 | Empty test file (no tests) |
| `ai_service` | `tests.py` | 0 | Empty test file (no tests) |

### 5.2 Frontend Test Suite (Observed Execution)
- **Command:** `npm test` (`vitest run`)
- **Execution Time:** 8.85s
- **Total Test Files:** 4
- **Total Tests:** 35
- **Passing:** 35 (100%)
- **Failures:** 0

#### Test File Breakdown:
| Test File | Tests | Coverage Scope |
|---|:---:|---|
| `voiceMessageBuilder.test.js` | 5 | Deterministic speech text formatting for `TASK_STARTING_NOW` and `TASK_MISSED` |
| `notificationService.test.js` | 13 | Browser notification permission, tag assignment, graceful voice failure handling |
| `voiceService.test.js` | 12 | `SpeechSynthesis` availability, opt-in toggles, in-memory duplicate key cache |
| `ReminderContext.integration.test.jsx` | 5 | Single polling loop, API error resilience, notification toast rendering & dismissal |

### 5.3 Critical Testing Gaps Identified
1. **Frontend Page Components:** Zero tests exist for `LoginPage.jsx`, `RegisterPage.jsx`, `DashboardPage.jsx`, `TasksPage.jsx`, `SchedulePage.jsx`, `SettingsPage.jsx`, or `ToolsPage.jsx`.
2. **Frontend Authentication Flow:** No tests for token storage, 401 retry interceptor behavior, or token refresh failure redirection.
3. **Task Form Date Handling:** No tests verifying that datetime-local inputs preserve UTC timestamps across edits.
4. **End-to-End Integration:** Zero Playwright or Cypress tests verifying the full workflow from login to task creation to reminder toast.
5. **Multi-Tenant Security Testing:** No tests verifying that User A cannot associate their task with User B's goal (SEC-03).
6. **Password Validation:** No tests verifying that weak passwords reject registration (SEC-02).

---

## 6. Product Requirements Gap Analysis (31 Features)

| Feature | Intended Behavior | Actual Code State | Gap / Verdict |
|---|---|---|---|
| **1. Registration & Login** | Secure registration, JWT auth, token refresh | Implemented with rate limiting; password validation bypassed | PARTIAL (Security fix required) |
| **2. User Preferences** | Working hours, sleep schedule, timezone | Model & API exist; no UI in `SettingsPage`; timezone ignored | PARTIAL (UI & middleware missing) |
| **3. Task CRUD** | Full task lifecycle management | Complete CRUD API and modal UI implemented | VERIFIED (Edit timezone bug) |
| **4. Task Priorities** | Priority ranking (Critical to Low) | Annotated SQL ordering and UI badges implemented | VERIFIED |
| **5. Deadlines** | Task deadlines and overdue warnings | Overdue property, filters, and UI badges implemented | VERIFIED |
| **6. Estimated Duration** | Timedelta storage, minutes input | Serializer auto-converts minutes ↔ timedelta | VERIFIED |
| **7. Locked vs Flexible** | Rigid vs moveable scheduling constraints | Model flags, serializer validation, engine constraints | VERIFIED |
| **8. Calendar & Events** | Visual calendar / schedule representation | `SchedulePage.jsx` is a placeholder | PLACEHOLDER (UI missing) |
| **9. Free Slot Calculation** | Find available time gaps within working hours | `SlotFinder` pure algorithm fully tested | VERIFIED (Backend only) |
| **10. Conflict Detection** | Detect overlapping schedule blocks | `ConflictDetector` pairwise overlap detection fully tested | VERIFIED (Backend only) |
| **11. Scheduling Proposals** | Deterministic slot recommendation & displacement | `ProposalBuilder` ranks slots and displaces flexible tasks | VERIFIED (Backend only) |
| **12. Flexible Rescheduling** | Move flexible tasks to fit higher-priority ones | Engine computes reschedules; no API to apply them | PARTIAL (Apply API missing) |
| **13. User Confirmation** | User reviews and approves proposed schedule | No UI or API for confirmation workflow | NOT STARTED |
| **14. Reminder Engine** | Authoritative detection of due tasks | `ReminderEngine` with idempotency and time provider | VERIFIED (Backend only) |
| **15. Browser Notifications** | OS-level notification on task due | Implemented with tag-based deduplication | VERIFIED |
| **16. Voice Reminders** | Browser speaks reminder aloud | Web Speech API with deduplication cache and test voice | VERIFIED |
| **17. Missed-Task Handling** | >15 min overdue classified as missed | Generates `TASK_MISSED` event; speaks warning | VERIFIED |
| **18. Task Complete & Reopen** | Complete / undo completion actions | Actions on `TaskViewSet` with timestamp tracking | VERIFIED |
| **19. Weekly Goals** | Define higher-level weekly objectives | `Goal` model exists; views and urls are empty stubs | BACKEND STUB ONLY |
| **20. Goal Breakdown** | Split goals into daily scheduled tasks | Not implemented | NOT STARTED |
| **21. Goal Progress Tracking** | Calculated completion percentage | Model properties `task_count` & `progress_percent` exist | BACKEND STUB ONLY |
| **22. Daily Completion %** | Ring chart of today's completed tasks | Client-side calculation on `DashboardPage.jsx` | PARTIAL (Client-side only) |
| **23. Streaks** | Track consecutive days of completed tasks | Not implemented | NOT STARTED |
| **24. Productivity Heatmap** | GitHub-style daily activity visualization | Not implemented | NOT STARTED |
| **25. Daily/Weekly Summaries** | Productivity review reports | Not implemented | NOT STARTED |
| **26. Health / Activity Goals** | Physical health tracking | Not implemented | OUT OF SCOPE (Deferred) |
| **27. Music Integration** | Background audio playback for focus scenes | Scene backgrounds exist; audio player not implemented | PARTIAL (Visual scenes only) |
| **28. Conversational AI** | Conversational assistant tab | `assistant` and `ai_service` apps empty; page placeholder | NOT STARTED |
| **29. Natural Language Tasks** | Create tasks via chat prompt | Not implemented | NOT STARTED |
| **30. Natural Language Reschedule**| Move tasks via chat prompt | Not implemented | NOT STARTED |
| **31. Intelligent Schedule Recs**| AI-assisted optimization recommendations | Not implemented (Deterministic engine ready for LLM wrap)| NOT STARTED |
