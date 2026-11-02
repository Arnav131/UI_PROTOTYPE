# Comprehensive End-to-End User Testing Runbook
## AI-Powered Personal Productivity Assistant & Deterministic Scheduler

> **Document Version:** 1.0  
> **Target Audience:** Testers, QA Engineers, Product Reviewers, and End Users  
> **Platform Support:** Modern Web Browsers (Chrome, Edge, Firefox, Safari)  
> **Backend Architecture:** Django REST Framework + SQLite/PostgreSQL  
> **Frontend Architecture:** React 18 + Vite + Glassmorphic UI Design System  
> **AI Engine:** Groq Cloud LPU (`llama-3.3-70b-versatile` / Tool-Calling Enabled)

---

## Table of Contents
1. [Prerequisites & System Startup](#1-prerequisites--system-startup)
2. [Module 1: Authentication & Security Testing](#2-module-1-authentication--security-testing)
3. [Module 2: Dashboard & Productivity Heatmap](#3-module-2-dashboard--productivity-heatmap)
4. [Module 3: Task Management & Flexible Scheduling](#4-module-3-task-management--flexible-scheduling)
5. [Module 4: Interactive Schedule Timeline & Conflict Visualizer](#5-module-4-interactive-schedule-timeline--conflict-visualizer)
6. [Module 5: Groq AI Assistant with Tool Calling](#6-module-5-groq-ai-assistant-with-tool-calling)
7. [Module 6: Strategic Goals Engine](#7-module-6-strategic-goals-engine)
8. [Module 7: Focus Clock & Pomodoro Workspace](#8-module-7-focus-clock--pomodoro-workspace)
9. [Module 8: Preferences, Timezones & Visual Themes](#9-module-8-preferences-timezones--visual-themes)
10. [Automated Testing Quick Reference](#10-automated-testing-quick-reference)
11. [Troubleshooting & FAQ](#11-troubleshooting--faq)

---

## 1. Prerequisites & System Startup

Before beginning user testing, verify that both the backend API server and frontend development server are active and configured.

### 1.1 Verify Backend Environment (`backend/.env`)
Ensure your `backend/.env` file contains your Groq API key:
```env
SECRET_KEY=django-insecure-test-environment-key
DEBUG=True
ALLOWED_HOSTS=localhost,127.0.0.1
GROQ_API_KEY=your_groq_api_key_here
```

### 1.2 Start the Backend Server (Terminal 1)
```powershell
cd "d:\ML_PROJECTS\new project for ui\backend"
python manage.py migrate
python manage.py runserver 127.0.0.1:8000
```
> **Expected Output:** `Starting development server at http://127.0.0.1:8000/`

### 1.3 Start the Frontend Client (Terminal 2)
```powershell
cd "d:\ML_PROJECTS\new project for ui\frontend"
npm install
npm run dev
```
> **Expected Output:** `Local: http://localhost:5173/`

### 1.4 Open the Application
Launch your browser (Chrome or Edge recommended) and navigate to:
**`http://localhost:5173/`**

---

## 2. Module 1: Authentication & Security Testing

Test user registration, strict password enforcement, multi-tenant isolation, and JWT session lifecycle.

### Test 1.1: Password Policy Validation (Negative Test)
1. Click **"Register"** or navigate to `http://localhost:5173/register`.
2. Enter:
   - **Username:** `testuser_security`
   - **Email:** `testuser@example.com`
   - **Password:** `short`
   - **Confirm Password:** `short`
3. Click **"Create Account"**.
4. **Expected Result:**
   - Registration is blocked.
   - A clear error message appears indicating password requirements (minimum 8 characters, combination of letters, numbers, or symbols).

### Test 1.2: Successful User Registration & Automatic Login
1. On the registration page, enter:
   - **Username:** `qa_tester_alpha`
   - **Email:** `qa_tester@domain.com`
   - **Password:** `StrongPass123!`
   - **Confirm Password:** `StrongPass123!`
2. Click **"Create Account"**.
3. **Expected Result:**
   - Account is created in the database.
   - JWT Access and Refresh tokens are securely stored in client state.
   - User is instantly redirected to the **Dashboard** (`http://localhost:5173/`).
   - The top navigation bar displays `qa_tester_alpha` and a Logout button.

### Test 1.3: Logout & Protected Route Shielding
1. Click the **Logout** button in the navigation header.
2. Observe redirect to the **Login** screen (`/login`).
3. In your browser's address bar, attempt to navigate directly to:
   - `http://localhost:5173/tasks`
   - `http://localhost:5173/schedule`
   - `http://localhost:5173/goals`
4. **Expected Result:**
   - All protected routes automatically bounce unauthenticated traffic back to `/login`.
   - No sensitive data or flash of protected content is visible.

### Test 1.4: User Login & Session Persistence
1. On the `/login` screen, enter:
   - **Username:** `qa_tester_alpha`
   - **Password:** `StrongPass123!`
2. Click **"Sign In"**.
3. **Expected Result:**
   - Smooth transition back to the Dashboard.
   - Refreshing the browser page (`F5`) keeps the user authenticated without requiring re-login.

---

## 3. Module 2: Dashboard & Productivity Heatmap

Verify high-level productivity metrics, daily streak calculation, focus hours, and the 90-day GitHub-style activity contribution grid.

### Test 2.1: Metric Cards Display
1. Navigate to the **Dashboard** (`/`).
2. Verify the 4 primary metric cards:
   - **Tasks Due Today:** Shows the count of tasks scheduled for today.
   - **Completion Streak:** Displays consecutive days with at least one completed task (e.g. `1 day` or `0 days`).
   - **Focus Time:** Calculates total minutes/hours of completed work (e.g. `2.5 hrs` or `0 min`).
   - **Active Goals:** Reflects ongoing strategic objectives.
3. **Expected Result:**
   - Cards render with smooth glassmorphism styling and clear numeric counters.

### Test 2.2: 90-Day Productivity Activity Heatmap
1. Scroll down to the **"Productivity Activity"** section.
2. Observe the calendar grid containing tiles for the last 90 days.
3. Hover your mouse over individual tiles.
4. **Expected Result:**
   - A tooltip appears displaying the specific date and task completion count (e.g., `2026-11-02: 3 tasks completed`).
   - The color legend beneath indicates activity intensity (from subtle dark to vibrant green/accent).

### Test 2.3: Strategic Goals Snapshot
1. Check the **"Strategic Goals"** card on the right side of the dashboard.
2. Verify that it displays high-level progress bars and quick links to the full Goals page.

---

## 4. Module 3: Task Management & Flexible Scheduling

Test the task CRUD lifecycle, priority badges, duration calculations, deadline tracking, and flexible vs. locked scheduling attributes.

### Test 3.1: Create a Normal Flexible Task
1. Navigate to **Tasks** (`/tasks`).
2. Click the **"+ New Task"** button.
3. In the modal, enter:
   - **Title:** `Compile Sprint Architecture Documentation`
   - **Description:** `Finalize API schemas and deployment topology diagrams`
   - **Priority:** `HIGH`
   - **Duration (min):** `60`
   - **Schedule Start:** Set to today at 10:00 AM
   - **Deadline:** Set to today at 6:00 PM
   - **Locked:** Unchecked
   - **Flexible:** Checked
4. Click **"Create Task"**.
5. **Expected Result:**
   - Modal closes immediately.
   - Task card appears in the list with an orange `HIGH` badge, `⏱ 60min`, and schedule timestamp.

### Test 3.2: Create a Locked Time-Sensitive Task
1. Click **"+ New Task"**.
2. Enter:
   - **Title:** `Client Stakeholder Review Meeting`
   - **Priority:** `CRITICAL`
   - **Duration (min):** `30`
   - **Schedule Start:** Set to today at 2:00 PM
   - **Deadline:** Set to today at 2:30 PM
   - **Locked:** Checked (🔒)
3. Click **"Create Task"**.
4. **Expected Result:**
   - Task displays a red `CRITICAL` priority tag and a `🔒` locked icon.
   - *Note:* The deterministic scheduler will treat this task as an immovable constraint.

### Test 3.3: Filter Tasks by Status & Priority
1. Use the filter dropdowns at the top of the Tasks page:
   - Select **Priority: CRITICAL** -> Only the client meeting is displayed.
   - Select **Priority: HIGH** -> Only the architecture documentation task is displayed.
   - Reset to **All Priorities**.
2. **Expected Result:**
   - Filter operates instantly without needing a full-page reload.

### Test 3.4: Complete and Reopen a Task
1. Click the checkmark circle icon next to `Compile Sprint Architecture Documentation`.
2. **Expected Result:**
   - Task text is formatted with a strikethrough.
   - Task moves into completed state.
   - Return to the Dashboard (`/`) and observe that the **Focus Time** and **Heatmap** reflect the completed 60 minutes.
3. Return to `/tasks` and click the checkbox again to reopen it.
4. **Expected Result:** Task status smoothly returns to `TODO`.

---

## 5. Module 4: Interactive Schedule Timeline & Conflict Visualizer

Verify deterministic schedule slot allocation, visual overlap detection, and automatic rescheduling of flexible tasks.

### Test 4.1: Timeline View & Time-Grid Rendering
1. Navigate to **Schedule** (`/schedule`).
2. Observe the visual 24-hour timeline spanning working hours (e.g., 9:00 AM – 10:00 PM).
3. Confirm that tasks created in Module 3 with scheduled start times appear as colored blocks corresponding to their duration.

### Test 4.2: Conflict Detection Visualizer
1. Create a third task scheduled to overlap directly with an existing locked task:
   - **Title:** `Urgent Server Patching`
   - **Schedule Start:** Set to 2:00 PM (identical to the locked `Client Stakeholder Review Meeting`).
   - **Duration:** `45` minutes.
2. Return to `/schedule`.
3. **Expected Result:**
   - The scheduler flags an overlapping time conflict.
   - Visual indicator highlights the collision at 2:00 PM.

### Test 4.3: Request Slot Proposal & Auto-Reschedule
1. Click **"Suggest Optimal Slot"** or ask the Assistant in Module 5 to resolve conflicts.
2. The deterministic scheduler identifies that `Client Stakeholder Review Meeting` is locked (`is_locked=True`) and moves `Urgent Server Patching` to the next available gap (e.g., 2:30 PM or 3:00 PM).
3. Click **"Apply Schedule Proposal"**.
4. **Expected Result:**
   - Task blocks rearrange instantly on the timeline with zero overlapping borders.

---

## 6. Module 5: Groq AI Assistant with Tool Calling

Test conversational orchestration powered by Groq LPU fast inference (`llama-3.3-70b-versatile`), automated tool calling (`create_task`, `query_tasks`, `suggest_schedule_slot`), proposal approval cards, and text-to-speech.

### Test 5.1: Assistant Interface & Health Status
1. Navigate to **AI Assistant** (`/assistant`).
2. Verify the status indicator at the top:
   - Green pulse dot with **"Online • Groq LPU Fast Inference"**.
3. Confirm existing conversation sessions in the left sidebar.

### Test 5.2: Natural Language Task Creation via Tool Calling
1. In the chat input box at the bottom, type:
   ```text
   Create a 45 minute high priority task called Verify Security Headers
   ```
2. Click **"Send"** (or press `Enter`).
3. **Expected Result:**
   - A pulsing thinking indicator appears (`Synthesizing schedule & tasks •••`).
   - Within 1–2 seconds, the Groq assistant executes the `create_task` tool.
   - The assistant's response bubble displays:
     - Friendly confirmation message.
     - A blue tool badge: `⚡ Executed create_task`.
4. Navigate to `/tasks` to confirm that `Verify Security Headers` exists with priority `HIGH` and duration `45 min`.

### Test 5.3: Querying Today's Schedule
1. Return to `/assistant`.
2. Send:
   ```text
   What tasks do I have scheduled for today?
   ```
3. **Expected Result:**
   - Assistant executes `query_tasks`.
   - Returns a structured summary listing your active tasks, scheduled times, and priorities.

### Test 5.4: Interactive Schedule Proposal Card
1. Send:
   ```text
   I need 90 minutes to focus on database index optimization. Find me the best time slot today.
   ```
2. **Expected Result:**
   - Assistant calls the deterministic scheduling engine.
   - The assistant response renders an interactive **"Proposed Schedule Slot"** card showing:
     - Start and end time of the proposed slot.
     - Any required flexible reschedules.
     - A **"Confirm & Apply Slot"** action button.
3. Click **"Confirm & Apply Slot"**.
4. **Expected Result:**
   - Button transforms into `✓ Applied to Schedule`.
   - Check `/schedule` to verify the task is now booked into that slot.

### Test 5.5: Voice Read Aloud (Text-to-Speech)
1. On any assistant reply bubble, click the speaker icon (`🔊`).
2. **Expected Result:**
   - Browser Web Speech Synthesis articulates the assistant's response aloud cleanly.

### Test 5.6: Chat Thread Management
1. In the left sidebar, click **"✨ New Chat"**.
2. A fresh conversation session opens.
3. Switch back to your previous thread in the sidebar.
4. **Expected Result:** All prior messages, tool badges, and proposal cards remain intact.

---

## 7. Module 6: Strategic Goals Engine

Test multi-tier objective tracking, associating tasks with strategic goals, live progress calculation, and goal lifecycle states.

### Test 6.1: Create a Strategic Goal
1. Navigate to **Goals** (`/goals`).
2. Click **"✨ New Goal"**.
3. In the modal, enter:
   - **Goal Title:** `Launch Production Release v1.0`
   - **Description:** `Complete all QA tests, security audits, and deploy to staging`
   - **Status:** `ACTIVE`
   - **Target Date:** Pick a date 14 days from today.
4. Click **"Create Goal"**.
5. **Expected Result:**
   - Goal card renders with a `0% Completed` progress bar and a countdown chip (e.g. `14 days remaining`).

### Test 6.2: Link Tasks to Goal
1. On the new goal card, click **"+ Link Task"**.
2. Select an existing task from the dropdown (e.g. `Verify Security Headers`).
3. Click **"Attach"**.
4. Repeat for a second task (e.g. `Compile Sprint Architecture Documentation`).
5. **Expected Result:**
   - The goal card shows `2 linked tasks`.
   - The progress bar reflects the proportion of completed tasks (e.g. 0% or 50%).

### Test 6.3: Check off Subtask within Goal
1. Click on the goal card to expand its linked task checklist.
2. Check the box next to `Verify Security Headers`.
3. **Expected Result:**
   - Task title displays with strikethrough.
   - The goal's progress bar smoothly animates from `0%` to `50%`.
   - Navigate to `/tasks` and verify the task status is synced to `COMPLETED`.

### Test 6.4: Goal Status Filters
1. Click the status tabs at the top:
   - `ACTIVE` -> Displays open goals.
   - `COMPLETED` -> Displays finished goals.
   - `ALL` -> Displays all goals.
2. Click the checkmark icon (`✓ Complete`) on the goal card.
3. **Expected Result:** Progress bar hits `100%` and status badge updates to `COMPLETED`.

---

## 8. Module 7: Focus Clock & Pomodoro Workspace

Test the integrated Pomodoro focus timer, work/break cycle switching, live digital clock, and audible finish notifications.

### Test 7.1: Pomodoro 25-Minute Work Interval
1. Navigate to the Focus / Pomodoro widget (accessible via navigation bar or Dashboard widget).
2. Verify the initial timer displays `25:00`.
3. Click **"Start"**.
4. **Expected Result:**
   - Timer counts down second-by-second (`24:59`, `24:58`...).
   - Action button toggles to **"Pause"**.
5. Click **"Pause"** -> Countdown freezes. Click **"Resume"** -> Countdown continues.

### Test 7.2: Short Break Interval
1. Click the **"Break (5 min)"** tab.
2. **Expected Result:**
   - Display resets to `05:00` with subtle green accent styling.
3. Click **"Reset"** to return to standard 25-minute focus session.

---

## 9. Module 8: Preferences, Timezones & Visual Themes

Test user customization, IANA timezone isolation, AI assistant voice tone configuration, and dynamic glassmorphic visual theme switching.

### Test 8.1: Timezone Configuration & Schedule Isolation
1. Navigate to **Settings / Preferences** (user avatar menu or `/settings`).
2. Change your timezone from default to:
   - `America/New_York` (EST) or `Asia/Kolkata` (IST).
3. Click **"Save Preferences"**.
4. **Expected Result:**
   - A success notification confirms the update.
   - Timestamps on Dashboard, Tasks, and Schedule instantly reflect the chosen timezone without UTC skew.

### Test 8.2: AI Assistant Tone Switching
1. In Preferences, change **Assistant Voice Tone** to:
   - `Formal` (Professional, concise, structured).
2. Save preferences.
3. Return to `/assistant` and send: `Good morning, what should I focus on?`
4. **Expected Result:**
   - The Groq AI assistant answers in a structured, concise, executive tone without casual slang.
5. Switch tone to `Casual` and observe the warmer, conversational response.

### Test 8.3: Theme Switching (Cyberpunk / Aurora / Dark Glass)
1. In the theme selector, switch between:
   - **Cyberpunk Neon:** Vibrant orange/magenta neon borders and deep obsidian glass.
   - **Glassmorphic Aurora:** Soft cyan/violet gradient illumination.
   - **Minimal Dark:** Ultra-clean grayscale glass with crisp contrast.
2. **Expected Result:**
   - The entire application updates its CSS variables, glassmorphic blur, and card backgrounds instantaneously without page reload.

---

## 10. Automated Testing Quick Reference

To execute the automated regression test suites locally before submitting changes:

### Full Backend Test Suite (144+ Tests)
```powershell
cd "d:\ML_PROJECTS\new project for ui\backend"
python manage.py test
```
*Coverage: Models, serializers, views, deterministic scheduler algorithms, Groq AI tool-calling, security audit (IDOR, password validation, JWT tampering).*

### Dedicated Security Audit Suite
```powershell
python manage.py test tests_security
```
*Coverage: Cross-tenant isolation on Tasks, Goals, and Assistant threads; IDOR prevention; timezone boundaries.*

### Frontend Vitest Suite (50+ Unit/Integration Tests)
```powershell
cd "d:\ML_PROJECTS\new project for ui\frontend"
npm test -- --run
```
*Coverage: Component rendering, API mock adapters, routing, Pomodoro state machines, heatmap calculation.*

### Headless Browser E2E Suite (Playwright)
```powershell
python backend/tests_e2e/test_browser_walkthrough.py
```
*Coverage: End-to-end multi-step user flow in real Chromium headless shell (Registration -> Dashboard -> Tasks -> Scheduler -> AI Chat Tool Call -> Strategic Goals).*

---

## 11. Troubleshooting & FAQ

| Issue | Cause | Solution |
| :--- | :--- | :--- |
| **Port 8000 already in use** | Another local process (e.g., uvicorn or python) is occupying port 8000. | Run backend on `8001`: `python manage.py runserver 127.0.0.1:8001`. The frontend Vite dev server will automatically proxy to `8001` when `VITE_BACKEND_URL` is set. |
| **"Failed to load chat history" on Assistant** | Backend server is offline or user token has expired. | Verify Django backend is running in Terminal 1. Log out and log back in to refresh JWT credentials. |
| **Assistant replies without tool pill** | User prompt was phrased ambiguously without clear intent to create or query a task. | Use direct commands such as `Create a 30m high priority task called X` or `Suggest a schedule slot for task Y`. |
| **Heatmap tiles are gray** | No tasks have been completed today in the database. | Mark at least one task as `COMPLETED` on `/tasks` or from a Goal checklist; the heatmap refreshes dynamically. |
| **Playwright Chromium missing** | Browser binaries not installed in local environment. | Execute `python -m playwright install chromium`. |

---
*End of User Testing Runbook.*
