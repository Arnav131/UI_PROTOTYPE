"""
Deterministic Smart Priority Scoring Engine.

Single source of truth for ranking tasks across TasksPage, SchedulePage,
and DayPlanner. Pure Python with zero AI calls, zero randomness, and
zero database side effects.
"""

from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from django.utils import timezone


BASE_PRIORITY_WEIGHTS = {
    "CRITICAL": 100,
    "HIGH": 60,
    "MEDIUM": 30,
    "LOW": 10,
}

PRIMARY_LABELS = {
    "CRITICAL": "Critical",
    "HIGH": "High",
    "MEDIUM": "Medium",
    "LOW": "Low",
}


def get_user_timezone(user) -> ZoneInfo:
    """Resolve the user's configured timezone safely, falling back to active/default TZ."""
    try:
        prefs = getattr(user, "preferences", None)
        tz_name = prefs.timezone if prefs and prefs.timezone else None
        if tz_name:
            return ZoneInfo(tz_name)
    except Exception:
        pass
    return timezone.get_current_timezone()


def get_user_local_now(user, now: datetime | None = None) -> datetime:
    """Return current datetime converted into the user's configured timezone."""
    base_now = now if now is not None else timezone.now()
    if timezone.is_naive(base_now):
        base_now = timezone.make_aware(base_now, timezone.utc)
    return base_now.astimezone(get_user_timezone(user))


def get_user_day_bounds(user, target_date) -> tuple[datetime, datetime]:
    """Return timezone-aware [start_of_day, start_of_next_day) for a user's local date."""
    tz = get_user_timezone(user)
    start = datetime(target_date.year, target_date.month, target_date.day, 0, 0, 0, tzinfo=tz)
    end = start + timedelta(days=1)
    return start, end


def compute_priority_score(
    *,
    priority: str,
    status: str = "TODO",
    deadline: datetime | None = None,
    estimated_duration: timedelta | None = None,
    scheduled_start: datetime | None = None,
    created_at: datetime | None = None,
    now: datetime | None = None,
    tz: ZoneInfo | None = None,
) -> dict:
    """
    Compute a deterministic priority score and human-readable reason tags.

    Formula:
      - Base priority: CRITICAL=100, HIGH=60, MEDIUM=30, LOW=10
      - Deadline urgency:
          * Overdue: +80 (+2 per extra overdue day, capped at +100)
          * Due today: +45
          * Due tomorrow: +25
          * Due within 3 days: +10
      - Quick-win tiebreaker:
          * <= 20 min: +8
          * <= 30 min: +4
      - Aging nudge:
          * Unscheduled and created >= 7 days ago: +5
    """
    if status in ("COMPLETED", "CANCELLED"):
        return {
            "score": 0,
            "reasons": [],
            "primary_reason": "Done" if status == "COMPLETED" else "Cancelled",
        }

    active_tz = tz or timezone.get_current_timezone()
    ref_now = now if now is not None else timezone.now()
    if timezone.is_naive(ref_now):
        ref_now = timezone.make_aware(ref_now, timezone.utc)
    local_now = ref_now.astimezone(active_tz)
    today = local_now.date()

    prio_key = (priority or "MEDIUM").upper()
    score = BASE_PRIORITY_WEIGHTS.get(prio_key, 30)
    reasons: list[str] = []

    # 1. Deadline / overdue urgency
    if deadline is not None:
        dl = deadline
        if timezone.is_naive(dl):
            dl = timezone.make_aware(dl, timezone.utc)
        dl_local = dl.astimezone(active_tz)
        if dl < ref_now:
            days_overdue = max(0, (today - dl_local.date()).days)
            bonus = min(100, 80 + days_overdue * 2)
            score += bonus
            reasons.append("Overdue")
        else:
            days_until = (dl_local.date() - today).days
            if days_until == 0:
                score += 45
                reasons.append("Due today")
            elif days_until == 1:
                score += 25
                reasons.append("Due tomorrow")
            elif days_until <= 3:
                score += 10
                reasons.append(f"Due in {days_until}d")

    # 2. Quick-win tiebreaker
    if estimated_duration is not None:
        mins = int(estimated_duration.total_seconds() // 60)
        if 0 < mins <= 20:
            score += 8
            reasons.append("Quick win")
        elif 20 < mins <= 30:
            score += 4

    # 3. Aging nudge for unscheduled backlog items
    if scheduled_start is None and created_at is not None:
        cr = created_at
        if timezone.is_naive(cr):
            cr = timezone.make_aware(cr, timezone.utc)
        age_days = (ref_now - cr).days
        if age_days >= 7:
            score += 5
            reasons.append("Aging")

    primary_reason = reasons[0] if reasons else PRIMARY_LABELS.get(prio_key, "Medium")
    return {
        "score": int(score),
        "reasons": reasons,
        "primary_reason": primary_reason,
    }


def score_task_instance(task, user=None, now: datetime | None = None) -> dict:
    """Convenience wrapper to score a Django Task model instance."""
    owner = user or getattr(task, "user", None)
    tz = get_user_timezone(owner) if owner is not None else timezone.get_current_timezone()
    return compute_priority_score(
        priority=task.priority,
        status=task.status,
        deadline=task.deadline,
        estimated_duration=task.estimated_duration,
        scheduled_start=task.scheduled_start,
        created_at=task.created_at,
        now=now,
        tz=tz,
    )
