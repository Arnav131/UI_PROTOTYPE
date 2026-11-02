"""
AI Client Wrapper for Productivity Assistant.
Interfaces with Groq LPUs (ultra-fast inference with native tool-calling),
tailoring prompts to user preferences, timezone, and current schedule state.
"""

import os
import json
import logging
from datetime import datetime
from django.conf import settings
from django.utils import timezone

from users.models import UserPreferences
from tasks.models import Task
from .tools import TOOL_DEFINITIONS, dispatch_tool_call

logger = logging.getLogger(__name__)


def build_system_prompt(user) -> str:
    """Generate dynamic system prompt with user context, tone, timezone, and working hours."""
    prefs, _ = UserPreferences.objects.get_or_create(user=user)
    local_now = timezone.localtime(timezone.now())
    
    tone = prefs.assistant_tone or "friendly"
    tone_instructions = {
        "friendly": "Be warm, encouraging, conversational, and helpful. Use friendly productivity encouragement.",
        "formal": "Be professional, structured, precise, and concise. Avoid colloquialisms.",
        "casual": "Be relaxed, direct, easy-going, and succinct.",
    }.get(tone.lower(), "Be warm, helpful, and concise.")

    work_start_str = prefs.preferred_work_start.strftime("%I:%M %p") if prefs.preferred_work_start else "09:00 AM"
    work_end_str = prefs.preferred_work_end.strftime("%I:%M %p") if prefs.preferred_work_end else "10:00 PM"

    # Brief snapshot of user's active tasks today
    today_tasks = Task.objects.filter(
        user=user,
        status__in=[Task.Status.TODO, Task.Status.IN_PROGRESS]
    ).order_by("scheduled_start", "priority")[:5]

    task_summary_lines = []
    for t in today_tasks:
        time_info = t.scheduled_start.strftime("%I:%M %p") if t.scheduled_start else "unscheduled"
        task_summary_lines.append(f"- [{t.priority}] {t.title} ({time_info})")
    task_summary = "\n".join(task_summary_lines) if task_summary_lines else "None pending"

    prompt = f"""You are the intelligent Personal Productivity Assistant for {user.get_full_name() or user.username}.
Your role is to help the user manage their tasks, resolve schedule conflicts, optimize focus time, and stay organized.

Current Local Date & Time: {local_now.strftime('%A, %B %d, %Y at %I:%M %p')} ({prefs.timezone})
User's Preferred Work Hours: {work_start_str} to {work_end_str}
Assistant Voice Tone: {tone.capitalize()} - {tone_instructions}

Current Active Tasks Snapshot:
{task_summary}

Tool Calling Guidelines:
1. When the user asks to create, add, or schedule a task, invoke `create_task`.
2. When the user asks what tasks they have, what's due, or to find something, invoke `query_tasks`.
3. When the user asks for the best time slot or schedule optimization, invoke `propose_schedule`.
4. When the user asks to move or reschedule a task, invoke `reschedule_task`.
5. After tools are executed, summarize clearly and concisely what action occurred. If a proposal or reschedule requires user approval, mention that they can confirm or adjust it directly on the action card.
6. Always respect the user's local timezone ({prefs.timezone}).
"""
    return prompt.strip()


class AssistantAIService:
    """Service handling multi-turn conversation and tool execution with Groq."""

    def __init__(self):
        self.api_key = getattr(settings, 'GROQ_API_KEY', '') or os.getenv('GROQ_API_KEY') or os.getenv('GROCQ_API_KEY', '')
        self.model = getattr(settings, 'GROQ_MODEL', 'qwen/qwen3.8-27b')
        self._client = None

    @property
    def client(self):
        if self._client is None and self.api_key:
            import groq
            self._client = groq.Groq(api_key=self.api_key)
        return self._client

    def generate_chat_response(self, user, conversation_history: list[dict], user_message: str) -> dict:
        """
        Execute assistant pipeline:
        1. Formulate system prompt with user context
        2. Call Groq with available tools
        3. Dispatch tool execution if requested
        4. Return final conversational reply, executed tools, and any interactive proposals
        """
        if not self.api_key:
            logger.warning("GROQ_API_KEY not configured. Returning fallback response.")
            return {
                "reply": "I am currently running in offline mode because the AI API key is not configured. Please set `GROQ_API_KEY` in `backend/.env` to enable full conversational capabilities.",
                "tool_calls": [],
                "tool_results": [],
                "proposals": []
            }

        try:
            system_prompt = build_system_prompt(user)

            # Build messages array
            messages = [{"role": "system", "content": system_prompt}]

            # Add recent conversation turns (keep last 10 messages for context)
            for msg in conversation_history[-10:]:
                role = msg.get("role") or ("user" if msg.get("sender") == "user" else "assistant")
                content = msg.get("content") or msg.get("text") or ""
                if content:
                    messages.append({"role": role, "content": content})

            # Add current user message
            messages.append({"role": "user", "content": user_message})

            # First inference call
            completion = self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                tools=TOOL_DEFINITIONS,
                tool_choice="auto",
                temperature=0.3,
                max_tokens=800
            )

            response_msg = completion.choices[0].message
            tool_calls = response_msg.tool_calls or []

            recorded_tool_calls = []
            recorded_tool_results = []
            proposals = []

            # If model made tool calls, execute them and feedback into conversation
            if tool_calls:
                # Add assistant message with tool calls to history
                messages.append(response_msg)

                for tc in tool_calls:
                    func_name = tc.function.name
                    raw_args = tc.function.arguments
                    try:
                        args = json.loads(raw_args) if isinstance(raw_args, str) else raw_args
                    except Exception as e:
                        logger.error(f"Failed to parse tool arguments '{raw_args}': {e}")
                        args = {}

                    logger.info(f"AI Assistant triggered tool: {func_name} with args: {args}")
                    tool_res = dispatch_tool_call(user, func_name, args)

                    recorded_tool_calls.append({
                        "id": tc.id,
                        "name": func_name,
                        "arguments": args
                    })
                    recorded_tool_results.append({
                        "tool_call_id": tc.id,
                        "name": func_name,
                        "result": tool_res
                    })

                    # If the tool generated an interactive proposal, collect it
                    if isinstance(tool_res, dict) and "proposal" in tool_res:
                        proposals.append(tool_res["proposal"])

                    # Append tool result message
                    messages.append({
                        "role": "tool",
                        "tool_call_id": tc.id,
                        "name": func_name,
                        "content": json.dumps(tool_res)
                    })

                # Follow-up completion to get natural language summary
                follow_up = self.client.chat.completions.create(
                    model=self.model,
                    messages=messages,
                    temperature=0.3,
                    max_tokens=500
                )
                final_reply = follow_up.choices[0].message.content or "Done! I've updated your schedule."
            else:
                final_reply = response_msg.content or "How can I help organize your schedule today?"

            return {
                "reply": final_reply,
                "tool_calls": recorded_tool_calls,
                "tool_results": recorded_tool_results,
                "proposals": proposals
            }

        except Exception as e:
            logger.exception(f"Error during AI Assistant execution: {e}")
            return {
                "reply": f"I encountered an error processing your request: {str(e)}. Please try again or verify your settings.",
                "tool_calls": [],
                "tool_results": [],
                "proposals": []
            }


ai_service_instance = AssistantAIService()
