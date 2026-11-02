"""
AI Tool Definitions and Execution Registry for Productivity Assistant.
Implements OpenAI-compatible Function Calling specifications supported by Groq LPUs.
"""

import logging
from datetime import datetime, timedelta, date, time
from django.utils import timezone
from django.db.models import Q
from dateutil import parser as date_parser

from tasks.models import Task
from users.models import UserPreferences
from scheduler.services import SchedulerService

logger = logging.getLogger(__name__)

# ============================================================================
# Tool Declarations (OpenAI / Groq Function Calling Schema)
# ============================================================================

TOOL_DEFINITIONS = [
    {
        "type": "function",
        "function": {
            "name": "create_task",
            "description": "Create a new productivity task for the user with priority, duration, deadline, or schedule.",
            "parameters": {
                "type": "object",
                "properties": {
                    "title": {
                        "type": "string",
                        "description": "The title or action name of the task"
                    },
                    "priority": {
                        "type": "string",
                        "enum": ["LOW", "MEDIUM", "HIGH", "CRITICAL"],
                        "description": "Task priority level. Default is MEDIUM."
                    },
                    "duration_minutes": {
                        "type": "integer",
                        "description": "Estimated duration in minutes (e.g. 30, 45, 60)"
                    },
                    "deadline": {
                        "type": "string",
                        "description": "Target completion deadline in ISO format (e.g. 2026-11-03T18:00:00) or YYYY-MM-DD HH:MM"
                    },
                    "scheduled_start": {
                        "type": "string",
                        "description": "Scheduled start time in ISO format or YYYY-MM-DD HH:MM if specific slot is requested"
                    },
                    "scheduled_end": {
                        "type": "string",
                        "description": "Scheduled end time in ISO format or YYYY-MM-DD HH:MM"
                    },
                    "description": {
                        "type": "string",
                        "description": "Detailed notes or description for the task"
                    }
                },
                "required": ["title"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "query_tasks",
            "description": "Search and retrieve user's existing tasks filtered by status, date, priority, or search term.",
            "parameters": {
                "type": "object",
                "properties": {
                    "status": {
                        "type": "string",
                        "enum": ["TODO", "IN_PROGRESS", "COMPLETED", "CANCELLED", "ALL"],
                        "description": "Filter by task status. Defaults to active (TODO and IN_PROGRESS)."
                    },
                    "date": {
                        "type": "string",
                        "description": "Specific date in YYYY-MM-DD format, or 'today', 'tomorrow' to filter scheduled or due tasks"
                    },
                    "priority": {
                        "type": "string",
                        "enum": ["LOW", "MEDIUM", "HIGH", "CRITICAL"],
                        "description": "Filter by priority level"
                    },
                    "search_query": {
                        "type": "string",
                        "description": "Free text search matching task title or description"
                    }
                }
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "propose_schedule",
            "description": "Calculate an optimal, conflict-free schedule slot for a task using the deterministic scheduler engine.",
            "parameters": {
                "type": "object",
                "properties": {
                    "task_id": {
                        "type": "string",
                        "description": "UUID of an existing un-scheduled or existing task"
                    },
                    "title": {
                        "type": "string",
                        "description": "Title if proposing for a hypothetical/new task"
                    },
                    "duration_minutes": {
                        "type": "integer",
                        "description": "Duration in minutes if proposing for a hypothetical/new task"
                    },
                    "target_date": {
                        "type": "string",
                        "description": "Target date in YYYY-MM-DD format (defaults to today or tomorrow)"
                    }
                }
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "reschedule_task",
            "description": "Reschedule an existing task to a new start/end time. Requires user approval before applying.",
            "parameters": {
                "type": "object",
                "properties": {
                    "task_id": {
                        "type": "string",
                        "description": "UUID of the task to reschedule"
                    },
                    "new_start": {
                        "type": "string",
                        "description": "New start time in ISO format or YYYY-MM-DD HH:MM"
                    },
                    "new_end": {
                        "type": "string",
                        "description": "New end time in ISO format or YYYY-MM-DD HH:MM"
                    },
                    "reason": {
                        "type": "string",
                        "description": "Reason for rescheduling"
                    }
                },
                "required": ["task_id", "new_start"]
            }
        }
    }
]


# ============================================================================
# Date / Time Parsing Utilities
# ============================================================================

def parse_iso_datetime(dt_str: str) -> datetime | None:
    """Parse a flexible datetime string into timezone-aware datetime."""
    if not dt_str:
        return None
    try:
        dt = date_parser.parse(dt_str)
        if timezone.is_naive(dt):
            dt = timezone.make_aware(dt, timezone.get_current_timezone())
        return dt
    except Exception as e:
        logger.warning(f"Failed to parse datetime '{dt_str}': {e}")
        return None


# ============================================================================
# Tool Implementations
# ============================================================================

def execute_create_task(user, title: str, priority: str = "MEDIUM", duration_minutes: int | None = None,
                        deadline: str | None = None, scheduled_start: str | None = None,
                        scheduled_end: str | None = None, description: str = "") -> dict:
    """Create a task for the authenticated user."""
    prio_map = {
        "LOW": Task.Priority.LOW,
        "MEDIUM": Task.Priority.MEDIUM,
        "HIGH": Task.Priority.HIGH,
        "CRITICAL": Task.Priority.CRITICAL,
    }
    task_priority = prio_map.get(str(priority).upper(), Task.Priority.MEDIUM)

    est_duration = None
    if duration_minutes and int(duration_minutes) > 0:
        est_duration = timedelta(minutes=int(duration_minutes))

    parsed_deadline = parse_iso_datetime(deadline) if deadline else None
    parsed_start = parse_iso_datetime(scheduled_start) if scheduled_start else None
    parsed_end = parse_iso_datetime(scheduled_end) if scheduled_end else None

    if parsed_start and not parsed_end:
        dur = est_duration or timedelta(minutes=30)
        parsed_end = parsed_start + dur
    elif parsed_start and parsed_end and not est_duration:
        est_duration = parsed_end - parsed_start

    task = Task.objects.create(
        user=user,
        title=title.strip(),
        description=description.strip(),
        priority=task_priority,
        estimated_duration=est_duration,
        deadline=parsed_deadline,
        scheduled_start=parsed_start,
        scheduled_end=parsed_end,
    )

    return {
        "success": True,
        "action": "task_created",
        "task": {
            "id": str(task.id),
            "title": task.title,
            "priority": task.priority,
            "status": task.status,
            "duration_minutes": int(task.estimated_duration.total_seconds() // 60) if task.estimated_duration else None,
            "deadline": task.deadline.isoformat() if task.deadline else None,
            "scheduled_start": task.scheduled_start.isoformat() if task.scheduled_start else None,
            "scheduled_end": task.scheduled_end.isoformat() if task.scheduled_end else None,
        },
        "message": f"Created task '{task.title}' with priority {task.priority}."
    }


def execute_query_tasks(user, status: str = "ACTIVE", date: str | None = None,
                        priority: str | None = None, search_query: str | None = None) -> dict:
    """Search tasks owned by the authenticated user."""
    qs = Task.objects.filter(user=user)

    status_upper = str(status).upper() if status else "ACTIVE"
    if status_upper in ["TODO", "IN_PROGRESS", "COMPLETED", "CANCELLED"]:
        qs = qs.filter(status=status_upper)
    elif status_upper != "ALL":
        qs = qs.filter(status__in=[Task.Status.TODO, Task.Status.IN_PROGRESS])

    if priority:
        qs = qs.filter(priority=str(priority).upper())

    if search_query:
        qs = qs.filter(Q(title__icontains=search_query) | Q(description__icontains=search_query) | Q(notes__icontains=search_query))

    if date:
        date_str = str(date).lower().strip()
        local_now = timezone.localtime(timezone.now())
        target_d = None
        if date_str == "today":
            target_d = local_now.date()
        elif date_str == "tomorrow":
            target_d = local_now.date() + timedelta(days=1)
        else:
            try:
                target_d = datetime.strptime(date_str, "%Y-%m-%d").date()
            except ValueError:
                pass

        if target_d:
            # Match tasks scheduled on this day or with deadline on this day
            qs = qs.filter(
                Q(scheduled_start__date=target_d) |
                Q(deadline__date=target_d)
            )

    tasks_data = []
    for t in qs.order_by("scheduled_start", "priority", "deadline")[:20]:
        tasks_data.append({
            "id": str(t.id),
            "title": t.title,
            "priority": t.priority,
            "status": t.status,
            "duration_minutes": int(t.estimated_duration.total_seconds() // 60) if t.estimated_duration else None,
            "scheduled_start": t.scheduled_start.isoformat() if t.scheduled_start else None,
            "scheduled_end": t.scheduled_end.isoformat() if t.scheduled_end else None,
            "deadline": t.deadline.isoformat() if t.deadline else None,
        })

    return {
        "success": True,
        "action": "tasks_retrieved",
        "count": len(tasks_data),
        "tasks": tasks_data
    }


def execute_propose_schedule(user, task_id: str | None = None, title: str | None = None,
                             duration_minutes: int | None = None, target_date: str | None = None) -> dict:
    """Propose an optimal schedule slot using deterministic SchedulerService."""
    target_task = None
    if task_id:
        try:
            target_task = Task.objects.get(id=task_id, user=user)
        except Task.DoesNotExist:
            return {"success": False, "error": f"Task with ID {task_id} not found."}

    if target_task:
        proposal = SchedulerService.propose_schedule_for_task(user, target_task)
    else:
        dur = timedelta(minutes=int(duration_minutes or 30))
        task_data = {
            "title": title or "Focus Task",
            "estimated_duration": dur,
            "deadline": None
        }
        if target_date:
            try:
                d = datetime.strptime(target_date, "%Y-%m-%d").date()
                task_data["deadline"] = timezone.make_aware(datetime.combine(d, time(23, 59)))
            except ValueError:
                pass
        proposal = SchedulerService.propose_schedule_for_new_task(user, task_data)

    prop_data = proposal.to_dict()
    start_str = prop_data.get('proposed_start')
    end_str = prop_data.get('proposed_end')
    task_name = target_task.title if target_task else (title or "Focus Task")

    proposal_dict = {
        "task_id": proposal.task_id,
        "task_title": task_name,
        "status": proposal.status,
        "proposed_start": start_str,
        "proposed_end": end_str,
        "reason": proposal.reason,
        "has_conflicts": len(proposal.reschedules) > 0,
        "reschedules": prop_data.get('reschedules', []),
        "requires_confirmation": True
    }

    if proposal.proposed_start:
        time_desc = f"{proposal.proposed_start.strftime('%b %d at %I:%M %p')} to {proposal.proposed_end.strftime('%I:%M %p')}"
        msg = f"Proposed slot for '{task_name}': {time_desc} ({proposal.reason})."
    else:
        msg = f"Unable to find an open slot for '{task_name}' ({proposal.reason})."

    return {
        "success": proposal.status != "REJECTED",
        "action": "schedule_proposed",
        "proposal": proposal_dict,
        "message": msg
    }


def execute_reschedule_task(user, task_id: str, new_start: str, new_end: str | None = None, reason: str = "") -> dict:
    """Prepare a rescheduling proposal for an existing task requiring confirmation."""
    try:
        task = Task.objects.get(id=task_id, user=user)
    except Task.DoesNotExist:
        return {"success": False, "error": f"Task with ID {task_id} not found."}

    parsed_start = parse_iso_datetime(new_start)
    if not parsed_start:
        return {"success": False, "error": f"Invalid start datetime: {new_start}"}

    parsed_end = parse_iso_datetime(new_end) if new_end else None
    if not parsed_end:
        dur = task.estimated_duration or timedelta(minutes=30)
        parsed_end = parsed_start + dur

    proposal_dict = {
        "task_id": str(task.id),
        "task_title": task.title,
        "proposed_start": parsed_start.isoformat(),
        "proposed_end": parsed_end.isoformat(),
        "current_start": task.scheduled_start.isoformat() if task.scheduled_start else None,
        "current_end": task.scheduled_end.isoformat() if task.scheduled_end else None,
        "reason": reason,
        "reschedules": [],
        "requires_confirmation": True
    }

    return {
        "success": True,
        "action": "reschedule_proposed",
        "proposal": proposal_dict,
        "message": f"Reschedule proposal prepared for '{task.title}' to {parsed_start.strftime('%b %d at %I:%M %p')}. Ready for confirmation."
    }


# ============================================================================
# Central Dispatcher
# ============================================================================

TOOL_DISPATCH = {
    "create_task": execute_create_task,
    "query_tasks": execute_query_tasks,
    "propose_schedule": execute_propose_schedule,
    "reschedule_task": execute_reschedule_task,
}


def dispatch_tool_call(user, function_name: str, arguments: dict) -> dict:
    """Safely execute a declared tool call with user context."""
    func = TOOL_DISPATCH.get(function_name)
    if not func:
        return {
            "success": False,
            "error": f"Tool '{function_name}' is not recognized."
        }

    try:
        logger.info(f"Dispatching tool '{function_name}' for user {user.username}: {arguments}")
        result = func(user=user, **arguments)
        return result
    except Exception as e:
        logger.exception(f"Error executing tool '{function_name}': {e}")
        return {
            "success": False,
            "error": f"Failed executing {function_name}: {str(e)}"
        }
