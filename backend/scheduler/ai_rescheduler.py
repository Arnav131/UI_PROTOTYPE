"""
AI-Assisted Reschedule Suggestion Engine.

Computes real, conflict-free deterministic slot options (including displacing
a lower-priority flexible task to later today or tomorrow when a CRITICAL/missed
task has no free slot left), then optionally uses Groq LLM to rank and explain
the options in plain English.

Guarantees:
- Zero database writes (suggestions only; user applies chosen option via /apply/).
- Zero hallucinated times (LLM only ranks & explains verified options).
- Graceful deterministic fallback when GROQ_API_KEY is absent or times out.
"""

import json
import logging
import re
from datetime import date, datetime, timedelta

from django.conf import settings

from tasks.models import Task
from tasks.priority import get_user_local_now, score_task_instance
from users.models import UserPreferences
from .engine import PRIORITY_WEIGHTS, ScheduleBlock, SlotFinder
from .services import SchedulerService

logger = logging.getLogger("scheduler")


def _round_up_15(dt: datetime) -> datetime:
    mins = 15 * ((dt.minute // 15) + 1)
    delta = timedelta(
        minutes=mins - dt.minute,
        seconds=-dt.second,
        microseconds=-dt.microsecond,
    )
    return dt + delta


def _clamp_work_window(user, target_date: date, local_now: datetime) -> tuple[datetime, datetime]:
    ws, we = SchedulerService.get_working_hours(user, target_date)
    if target_date == local_now.date() and local_now > ws:
        ws = min(_round_up_15(local_now), we)
    return ws, we


def _fmt_time(dt: datetime, local_tz) -> str:
    return dt.astimezone(local_tz).strftime("%I:%M %p").lstrip("0")


def _fmt_day_label(dt: datetime, today: date, local_tz) -> str:
    d = dt.astimezone(local_tz).date()
    if d == today:
        return "today"
    if d == today + timedelta(days=1):
        return "tomorrow"
    return d.strftime("%b %d")


def _buffered(blocks: list[ScheduleBlock], buf: timedelta) -> list[ScheduleBlock]:
    if buf.total_seconds() <= 0:
        return blocks
    return [
        ScheduleBlock(
            task_id=b.task_id,
            title=b.title,
            start=b.start - buf,
            end=b.end + buf,
            priority=b.priority,
            is_locked=b.is_locked,
            is_flexible=b.is_flexible,
        )
        for b in blocks
    ]


def _build_deterministic_options(user, task: Task, target_date: date | None = None) -> tuple[dict, list[dict]]:
    prefs, _ = UserPreferences.objects.get_or_create(user=user)
    local_now = get_user_local_now(user)
    local_tz = local_now.tzinfo
    today = local_now.date()
    plan_date = target_date or today
    tomorrow = plan_date + timedelta(days=1)

    buf = timedelta(minutes=max(0, prefs.buffer_minutes or 0))
    duration = task.estimated_duration or timedelta(minutes=prefs.default_task_duration or 30)
    dur_mins = max(1, int(duration.total_seconds() // 60))

    meta = score_task_instance(task, user=user, now=local_now)
    is_missed = bool(
        task.scheduled_start
        and task.scheduled_start < local_now
        and task.status in (Task.Status.TODO, Task.Status.IN_PROGRESS)
    )
    is_urgent = (
        task.priority in (Task.Priority.CRITICAL, Task.Priority.HIGH)
        or is_missed
        or (task.deadline is not None and task.deadline <= local_now + timedelta(hours=24))
    )

    ws_today, we_today = _clamp_work_window(user, plan_date, local_now)
    ws_tmrw, we_tmrw = _clamp_work_window(user, tomorrow, local_now)

    today_blocks = [
        b
        for b in SchedulerService._fetch_schedule_blocks(user, ws_today - timedelta(hours=12), we_today + timedelta(hours=12))
        if b.task_id != str(task.id)
    ]
    tmrw_blocks = [
        b
        for b in SchedulerService._fetch_schedule_blocks(user, ws_tmrw - timedelta(hours=12), we_tmrw + timedelta(hours=12))
        if b.task_id != str(task.id)
    ]

    options: list[dict] = []

    # 1. Check earliest direct open slot on plan_date
    direct_today = None
    if ws_today < we_today:
        free_today = SlotFinder.find_free_slots(_buffered(today_blocks, buf), ws_today, we_today)
        fitting_today = SlotFinder.find_fitting_slots(free_today, duration)
        if fitting_today:
            slot = fitting_today[0]
            direct_today = {
                "id": "next_open_today",
                "label": f"Next open slot {_fmt_day_label(slot.start, today, local_tz)}",
                "strategy": "OPEN_SLOT",
                "task_id": str(task.id),
                "proposed_start": slot.start.isoformat(),
                "proposed_end": (slot.start + duration).isoformat(),
                "reschedules": [],
                "explanation": (
                    f"Fits cleanly into an open window {_fmt_day_label(slot.start, today, local_tz)} "
                    f"at {_fmt_time(slot.start, local_tz)}–{_fmt_time(slot.start + duration, local_tz)} "
                    f"without moving anything else."
                ),
            }

    # 2. Build lower-priority displacement option (move a lower-priority flexible task
    #    later today or to tomorrow so this task goes first!)
    displacement_option = None
    if ws_today < we_today and today_blocks:
        # Look up scores for candidate flexible tasks blocking plan_date
        candidate_blocks = [
            b for b in today_blocks
            if b.is_flexible and not b.is_locked and b.end > ws_today
        ]
        if candidate_blocks:
            candidate_ids = [b.task_id for b in candidate_blocks]
            candidate_tasks = {
                str(t.id): t for t in Task.objects.filter(id__in=candidate_ids, user=user)
            }
            ranked_candidates = []
            for b in candidate_blocks:
                ct = candidate_tasks.get(b.task_id)
                if not ct:
                    continue
                c_score = score_task_instance(ct, user=user, now=local_now)["score"]
                c_weight = PRIORITY_WEIGHTS.get(b.priority, 2)
                t_weight = PRIORITY_WEIGHTS.get(task.priority, 2)
                if c_score < meta["score"] or (is_missed and c_weight < t_weight):
                    ranked_candidates.append((c_score, c_weight, b.start, b, ct))

            ranked_candidates.sort(key=lambda item: (item[0], item[1], item[2]))

            for _c_score, _c_weight, _c_start, cand_block, cand_task in ranked_candidates:
                remaining = [b for b in today_blocks if b.task_id != cand_block.task_id]
                free_after = SlotFinder.find_free_slots(_buffered(remaining, buf), ws_today, we_today)
                fit_primary = SlotFinder.find_fitting_slots(free_after, duration)
                if not fit_primary:
                    continue

                p_start = fit_primary[0].start
                p_end = p_start + duration
                cand_dur = cand_block.end - cand_block.start

                # Prefer displacing into an earlier slot than direct open OR when no direct slot exists
                if direct_today is not None:
                    direct_start = datetime.fromisoformat(direct_today["proposed_start"])
                    if p_start >= direct_start:
                        continue

                # Find new slot for the displaced lower-priority task (later today -> fallback tomorrow)
                after_primary = remaining + [
                    ScheduleBlock(
                        task_id=str(task.id),
                        title=task.title,
                        start=p_start,
                        end=p_end,
                        priority=task.priority,
                        is_locked=False,
                        is_flexible=task.is_flexible,
                    )
                ]
                later_free = SlotFinder.find_free_slots(_buffered(after_primary, buf), ws_today, we_today)
                later_fit = SlotFinder.find_fitting_slots(later_free, cand_dur)

                if later_fit:
                    new_c_start = later_fit[0].start
                    new_c_end = new_c_start + cand_dur
                    move_where = f"later {_fmt_day_label(new_c_start, today, local_tz)} at {_fmt_time(new_c_start, local_tz)}"
                else:
                    tmrw_free = SlotFinder.find_free_slots(_buffered(tmrw_blocks, buf), ws_tmrw, we_tmrw)
                    tmrw_fit = SlotFinder.find_fitting_slots(tmrw_free, cand_dur)
                    if tmrw_fit:
                        new_c_start = tmrw_fit[0].start
                        new_c_end = new_c_start + cand_dur
                    else:
                        new_c_start = ws_tmrw
                        new_c_end = ws_tmrw + cand_dur
                    move_where = f"{_fmt_day_label(new_c_start, today, local_tz)} at {_fmt_time(new_c_start, local_tz)}"

                displacement_option = {
                    "id": "displace_lower_priority",
                    "label": f"Do first (move {cand_task.priority.lower()} task)",
                    "strategy": "SWAP_PRIORITY",
                    "task_id": str(task.id),
                    "proposed_start": p_start.isoformat(),
                    "proposed_end": p_end.isoformat(),
                    "reschedules": [
                        {
                            "task_id": str(cand_task.id),
                            "title": cand_task.title,
                            "priority": cand_task.priority,
                            "current_start": cand_block.start.isoformat(),
                            "current_end": cand_block.end.isoformat(),
                            "proposed_start": new_c_start.isoformat(),
                            "proposed_end": new_c_end.isoformat(),
                        }
                    ],
                    "explanation": (
                        f"Prioritizes \"{task.title}\" ({task.priority}) at {_fmt_time(p_start, local_tz)} "
                        f"and shifts lower-priority \"{cand_task.title}\" ({cand_task.priority}) to {move_where}."
                    ),
                }
                break

    # 3. Earliest open slot tomorrow (safe defer option)
    tomorrow_option = None
    free_tmrw = SlotFinder.find_free_slots(_buffered(tmrw_blocks, buf), ws_tmrw, we_tmrw)
    fit_tmrw = SlotFinder.find_fitting_slots(free_tmrw, duration)
    if fit_tmrw:
        t_start = fit_tmrw[0].start
        t_end = t_start + duration
        tomorrow_option = {
            "id": "first_slot_tomorrow",
            "label": f"Defer to {_fmt_day_label(t_start, today, local_tz)}",
            "strategy": "DEFER_TOMORROW",
            "task_id": str(task.id),
            "proposed_start": t_start.isoformat(),
            "proposed_end": t_end.isoformat(),
            "reschedules": [],
            "explanation": (
                f"Moves \"{task.title}\" to {_fmt_day_label(t_start, today, local_tz)} "
                f"at {_fmt_time(t_start, local_tz)}–{_fmt_time(t_end, local_tz)} if you want breathing room today."
            ),
        }

    # Order options sensibly: put swap first when task is missed/critical and no earlier slot fits
    if displacement_option and (is_missed or is_urgent or not direct_today):
        options.append(displacement_option)
    if direct_today:
        options.append(direct_today)
    if displacement_option and displacement_option not in options:
        options.append(displacement_option)
    if tomorrow_option:
        options.append(tomorrow_option)

    # Mark default recommendation deterministically
    for idx, opt in enumerate(options):
        opt["recommended"] = idx == 0

    context = {
        "task_id": str(task.id),
        "title": task.title,
        "priority": task.priority,
        "priority_score": meta["score"],
        "priority_reason": meta["primary_reason"],
        "duration_minutes": dur_mins,
        "is_missed": is_missed,
        "date": plan_date.isoformat(),
        "local_now": local_now.strftime("%Y-%m-%d %I:%M %p"),
    }
    return context, options


def _enhance_with_groq(context: dict, options: list[dict]) -> tuple[str, list[dict], bool]:
    """Use Groq LLM to rank & write concise human explanations grounded strictly in real options."""
    api_key = getattr(settings, "GROQ_API_KEY", "") or ""
    model = getattr(settings, "GROQ_MODEL", "llama-3.3-70b-versatile")
    if not api_key or not options:
        headline = (
            f"\"{context['title']}\" was missed — here's the best way to fit it in first."
            if context["is_missed"]
            else f"Suggested time slots for \"{context['title']}\" ({context['priority']})."
        )
        return headline, options, False

    compact_opts = [
        {
            "index": i,
            "id": o["id"],
            "strategy": o["strategy"],
            "label": o["label"],
            "proposed_start": o["proposed_start"],
            "moves": [r["title"] + " (" + r["priority"] + ")" for r in o["reschedules"]],
            "base_reason": o["explanation"],
        }
        for i, o in enumerate(options)
    ]

    prompt = (
        "You are a concise scheduling advisor. Choose the best option strictly from the list below "
        "without inventing new times. Return ONLY valid JSON with keys: "
        '"recommended_index" (int), "headline" (max 18 words), and "explanations" (list of strings, '
        "same length as options, max 22 words each).\n\n"
        f"Task: {json.dumps(context)}\n"
        f"Options: {json.dumps(compact_opts)}"
    )

    try:
        import groq

        client = groq.Groq(api_key=api_key, timeout=8.0)
        resp = client.chat.completions.create(
            model=model,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.2,
            max_tokens=300,
        )
        raw = (resp.choices[0].message.content or "").strip()
        match = re.search(r"\{.*\}", raw, re.DOTALL)
        if not match:
            raise ValueError("No JSON block in AI response")
        parsed = json.loads(match.group(0))

        rec_idx = int(parsed.get("recommended_index", 0))
        if not (0 <= rec_idx < len(options)):
            rec_idx = 0

        headline = str(parsed.get("headline") or "").strip()
        explanations = parsed.get("explanations")
        if isinstance(explanations, list) and len(explanations) == len(options):
            for i, text in enumerate(explanations):
                if isinstance(text, str) and text.strip():
                    options[i]["explanation"] = text.strip()

        for i, opt in enumerate(options):
            opt["recommended"] = i == rec_idx

        # Bubble recommended option to top
        options.sort(key=lambda o: (not o["recommended"],))
        return headline or f"AI recommends: {options[0]['label']}", options, True
    except Exception as exc:
        logger.warning("AI reschedule suggestion fallback to deterministic: %s", exc)
        headline = (
            f"\"{context['title']}\" was missed — prioritize it first using the top option."
            if context["is_missed"]
            else f"Smart suggestions for \"{context['title']}\" ({context['priority']})."
        )
        return headline, options, False


def suggest_reschedule_options(user, task: Task, target_date: date | None = None) -> dict:
    context, options = _build_deterministic_options(user, task, target_date=target_date)
    headline, ranked_options, ai_powered = _enhance_with_groq(context, options)
    return {
        "task": context,
        "headline": headline,
        "ai_powered": ai_powered,
        "options": ranked_options,
    }
