# System Architecture: Current Verified & Target Production

> **Repository:** [https://github.com/Arnav131/UI_PROTOTYPE](https://github.com/Arnav131/UI_PROTOTYPE)  
> **Status:** Current State Verified vs. Target Production Blueprint  
> **Date:** 2026-11-01

---

## 1. High-Level Architecture Overview

The system is a decoupled client-server architecture consisting of a **React Single-Page Application (SPA)** and a **Django REST Framework (DRF) backend API**.

### Current Verified Implementation
```mermaid
graph TD
    subgraph Browser ["Client Browser (React 18 SPA)"]
        UI["React UI (Vite)"]
        AC["AuthContext (JWT in localStorage)"]
        RC["ReminderContext (Single 15s Polling Loop)"]
        NS["NotificationService"]
        VS["VoiceService (Web Speech API)"]
        NT["NotificationToast (In-App UI)"]
        BN["Browser Notifications (OS Native)"]

        UI --> AC
        UI --> RC
        RC -->|polls /api/tasks/reminders/due/| API_Client["Axios API Client"]
        RC --> NS
        NS --> NT
        NS --> BN
        NS --> VS
    end

    subgraph Backend ["Django Backend (Python 3.10)"]
        URL["Root URLConf (/api/)"]
        AuthMiddleware["JWT Authentication Middleware"]
        Throttle["Throttling Layer (AnonRateThrottle / LocMemCache)"]
        
        subgraph DjangoApps ["Django Apps"]
            UsersApp["users (Auth, Profiles, Preferences)"]
            TasksApp["tasks (Task Model, Views, ReminderEngine)"]
            SchedulerApp["scheduler (Views, Services, Engine)"]
            GoalsApp["goals (Goal Model only - views stub)"]
            AssistantApp["assistant (Placeholder app)"]
            AIServiceApp["ai_service (Placeholder app)"]
        end

        subgraph PureEngine ["Pure Algorithmic Layer (No ORM)"]
            SlotFinder["SlotFinder (TimeSlot calculations)"]
            ConflictDetector["ConflictDetector (Overlap detection)"]
            ProposalBuilder["ProposalBuilder (Rank & displace)"]
        end

        DB[("SQLite Database (db.sqlite3)")]
    end

    API_Client -->|HTTP / JSON| URL
    URL --> AuthMiddleware
    AuthMiddleware --> Throttle
    Throttle --> DjangoApps
    TasksApp --> DB
    UsersApp --> DB
    GoalsApp --> DB
    SchedulerApp --> DB
    SchedulerApp -->|maps ORM models to dataclasses| PureEngine
```

---

## 2. Verified Data Flows

### 2.1 Authentication & Request Flow
```mermaid
sequenceDiagram
    autonumber
    actor User
    participant React as React (LoginPage.jsx)
    participant AuthContext as AuthContext
    participant Client as Axios Client (client.js)
    participant Django as Django (/api/auth/login/)
    participant JWT as SimpleJWT (TokenObtainPairView)
    participant DB as Database (auth_user)

    User->>React: Enters credentials & submits
    React->>Client: post('/auth/login/', {username, password})
    Client->>Django: HTTP POST /api/auth/login/
    Django->>JWT: LoginView.as_view() (Throttled)
    JWT->>DB: Query user & verify password hash
    DB-->>JWT: User verified
    JWT-->>Django: Access token (1h) + Refresh token (7d)
    Django-->>Client: HTTP 200 {access, refresh}
    Client->>Client: Store tokens in localStorage
    Client-->>AuthContext: Success
    AuthContext->>Client: get('/auth/me/') with Bearer token
    Client->>Django: HTTP GET /api/auth/me/
    Django-->>AuthContext: User profile {id, username, ...}
    AuthContext-->>React: User state populated -> Navigate to Dashboard
```

### 2.2 Task Lifecycle & State Flow
```mermaid
stateDiagram-v2
    [*] --> TODO: User creates task
    TODO --> IN_PROGRESS: Scheduled start arrives / User starts
    TODO --> COMPLETED: POST /api/tasks/{id}/complete/
    IN_PROGRESS --> COMPLETED: POST /api/tasks/{id}/complete/
    TODO --> CANCELLED: Status updated
    IN_PROGRESS --> CANCELLED: Status updated
    COMPLETED --> TODO: POST /api/tasks/{id}/reopen/
    CANCELLED --> TODO: POST /api/tasks/{id}/reopen/
    COMPLETED --> [*]
    CANCELLED --> [*]
```

---

## 3. Scheduling Architecture: Verified vs Intended

### 3.1 Intended Architecture
```text
Task Creation / Select Task
        ↓
Scheduler Service
        ↓
Constraint Check (Hard: Deadlines, Locked; Soft: Preferred Time)
        ↓
Slot Finder (Gaps in working hours)
        ↓
Conflict Detection
        ↓
Schedule Proposal Generated
        ↓
User Reviews Proposal in UI
        ↓
User Approves Proposal
        ↓
Persisted Schedule (Atomically committed to DB)
```

### 3.2 Verified Reality & Gap Analysis
```mermaid
flowchart TD
    Task["Task on Backend"] --> Svc["SchedulerService.propose_schedule_for_task()"]
    Svc --> Prefs["UserPreferences (Working Hours)"]
    Svc --> Blocks["_fetch_schedule_blocks() (Existing tasks)"]
    Blocks --> Engine["SchedulingEngine (engine.py)"]
    Engine --> SF["SlotFinder.find_free_slots()"]
    Engine --> CD["ConflictDetector.detect_conflicts()"]
    Engine --> PB["ProposalBuilder.create_proposal()"]
    PB --> Prop["ScheduleProposal dataclass"]
    Prop --> API["Response: /api/schedule/propose/"]

    API -.-> UI_Gap["MISSING: SchedulePage.jsx is an empty placeholder"]
    API -.-> Commit_Gap["MISSING: No /api/schedule/apply/ endpoint exists"]
    Commit_Gap -.-> DB_Commit[("Database: Atomic Schedule Persist")]

    classDef implemented fill:#2ecc71,stroke:#27ae60,color:#fff;
    classDef missing fill:#e74c3c,stroke:#c0392b,color:#fff;
    class Implemented,Task,Svc,Prefs,Blocks,Engine,SF,CD,PB,Prop,API implemented;
    class Missing,UI_Gap,Commit_Gap,DB_Commit missing;
```

**Key Architectural Findings on Scheduling:**
1. **Engine Layer is Pure and Robust:** `backend/scheduler/engine.py` (780 lines) is completely decoupled from Django ORM. It operates strictly on immutable dataclasses (`ScheduleBlock`, `TimeSlot`, `TaskRequest`, `Conflict`, `RescheduleItem`).
2. **Missing Persistence Endpoint:** The backend has `FreeSlotsView`, `ConflictsView`, and `ProposeScheduleView`, but has **zero endpoints to apply a proposal**. If a proposal displaces two flexible tasks to fit a high-priority task, there is no transactional endpoint to commit those changes.
3. **Frontend Schedule View Missing:** `frontend/src/pages/SchedulePage.jsx` does not render a timeline or interact with any scheduler endpoints.

---

## 4. Reminder & Voice Delivery Architecture

### 4.1 Current Implementation Flow
```mermaid
sequenceDiagram
    autonumber
    participant Poller as ReminderContext (15s setInterval)
    participant API as Django API (/api/tasks/reminders/due/)
    participant Engine as ReminderEngine
    participant DB as SQLite (tasks_task)
    participant Svc as NotificationService (Frontend)
    participant Toast as NotificationToast (In-App)
    participant OS as Browser Notification (OS API)
    participant Voice as VoiceService (SpeechSynthesis)

    Poller->>API: GET /api/tasks/reminders/due/ (Bearer token)
    API->>Engine: check_due_reminders(request.user)
    Engine->>DB: Query tasks (status IN [TODO, IN_PROGRESS], start <= now, last_reminded_at < start)
    DB-->>Engine: Eligible tasks
    loop For each due task
        Engine->>Engine: Compare elapsed time against 15m threshold
        alt elapsed <= 15 min
            Engine->>Engine: event_type = TASK_STARTING_NOW
        else elapsed > 15 min
            Engine->>Engine: event_type = TASK_MISSED
        end
        Engine->>DB: UPDATE tasks_task SET last_reminded_at = now
    end
    Engine-->>API: [ReminderEvent, ...]
    API-->>Poller: 200 OK {"reminders": [...]}
    alt Reminders list not empty
        Poller->>Svc: processReminder(reminder)
        Svc->>Toast: Append to notifications[] state (Auto-dismisses in 8s)
        Svc->>OS: new Notification(title, {body, tag: task_id})
        opt Voice enabled by user & supported
            Svc->>Voice: speakOnce(task_id:event_type, text)
            Voice->>Voice: Check in-memory spokenKeys Set
            Voice->>Voice: window.speechSynthesis.speak(utterance)
        end
    end
```

### 4.2 Failure Points & Limitations of Current Reminder Pipeline
1. **Client Dependent Polling:** If the user closes the browser or device, zero reminders are processed. The backend has no cron worker, Celery beat, or push notification dispatch.
2. **Tab Inactivity Throttling:** Modern browsers throttle `setInterval` in background tabs (from 15s down to 1 minute or more), causing reminders to arrive with latency unless the tab is active.
3. **In-Memory Voice Deduplication:** The `spokenKeys` cache lives in JavaScript memory. A page refresh clears the set; if the backend re-emitted an event, it would be spoken again (mitigated by backend `last_reminded_at` idempotency).

---

## 5. Target Production Architecture

To take this application to production, the architecture must evolve to resolve security, scalability, and background notification limitations.

```mermaid
graph TB
    subgraph Clients ["Client Layer"]
        SPA["React SPA (Hosted on Vercel / Cloudflare Pages / Netlify)"]
        SW["Service Worker (Web Push API / Offline Caching)"]
    end

    subgraph Gateway ["Edge & Security Gateway"]
        CDN["Cloudflare CDN (DDoS Protection, SSL, Static Caching)"]
        Nginx["Reverse Proxy / TLS Termination (Nginx)"]
    end

    subgraph AppServer ["Application Tier"]
        WSGI["Gunicorn Workers (Django REST Framework)"]
        ASGI["Uvicorn Workers (Channels / WebSocket Support)"]
    end

    subgraph AsyncTier ["Asynchronous & Background Tier"]
        Redis[("Redis (Shared Cache, Throttle Storage, Celery Broker)")]
        CeleryWorker["Celery Worker (Scheduled Reminders & AI Tasks)"]
        CeleryBeat["Celery Beat (Background Clock & Periodic Checks)"]
    end

    subgraph DataTier ["Persistence Tier"]
        Postgres[("Managed PostgreSQL / Supabase")]
    end

    subgraph External ["External Services"]
        GeminiAPI["Google Gemini 2.0 API (Intent & Tools)"]
        PushService["Web Push Services (FCM / Mozilla Push)"]
    end

    SPA --> CDN
    CDN --> Nginx
    Nginx --> WSGI
    Nginx --> ASGI
    WSGI --> Postgres
    WSGI --> Redis
    ASGI --> Redis
    CeleryBeat --> Redis
    CeleryWorker --> Redis
    CeleryWorker --> Postgres
    CeleryWorker --> PushService
    CeleryWorker --> GeminiAPI
    SW --> PushService
```

---

## 6. Target AI Assistant Architecture (Gemini Integration)

The future AI assistant layer must be structured as a **deterministic tool-calling orchestration pipeline**, preventing raw LLM output from directly modifying the database without validation.

```mermaid
sequenceDiagram
    autonumber
    actor User
    participant ChatUI as AssistantPage.jsx
    participant AIView as Django Assistant View (/api/assistant/chat/)
    participant Gemini as Google Gemini API (gemini-2.0-flash)
    participant ToolRegistry as Backend Tool Registry & Validator
    participant Scheduler as SchedulerService / TaskViewSet
    participant DB as PostgreSQL Database

    User->>ChatUI: "Schedule 2 hours for Machine Learning study before Friday"
    ChatUI->>AIView: POST /api/assistant/chat/ {message, conversation_id}
    AIView->>Gemini: GenerateContent(prompt, tools=[create_task, propose_schedule, query_tasks])
    Note over Gemini: Gemini parses intent and emits structured tool call
    Gemini-->>AIView: ToolCall: propose_schedule({title: "ML study", duration: 120, deadline: "2026-11-06"})
    AIView->>ToolRegistry: Validate tool arguments & user permissions
    ToolRegistry->>Scheduler: propose_schedule_for_new_task(request.user, {...})
    Scheduler-->>ToolRegistry: ScheduleProposal {slot: "2026-11-04 10:00", reschedules: []}
    ToolRegistry-->>AIView: Tool Execution Result
    AIView->>Gemini: Send Tool Result
    Gemini-->>AIView: "Boss, I can schedule ML Study on Wednesday at 10 AM. Would you like me to book it?"
    AIView-->>ChatUI: HTTP 200 {response, proposal_id, requires_confirmation: true}
    ChatUI-->>User: Displays assistant message + "Confirm & Book" action card
    User->>ChatUI: Clicks "Confirm & Book"
    ChatUI->>AIView: POST /api/schedule/apply/ {proposal_id}
    AIView->>DB: Persist Task & Commit Schedule (Atomic Transaction)
    DB-->>ChatUI: Task created & scheduled successfully
```

### Architectural Safeguards for Gemini AI
1. **Zero Direct DB Mutations:** The LLM cannot execute SQL or bypass DRF serializers. Every action flows through standard service methods.
2. **Two-Phase Confirmation for Destructive Actions:** Actions that reschedule flexible tasks, delete tasks, or alter locked events require explicit user UI approval.
3. **Strict Function Schemas:** Tool parameters are strictly typed using Pydantic / DRF serializers with constraint validation before reaching the scheduler.
4. **Context Window Management:** Conversation history is stored in a structured `AssistantSession` model, truncating older messages and preserving user preferences as system instructions.
