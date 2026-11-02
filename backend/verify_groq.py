import os
import sys
import json
from dotenv import load_dotenv

if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8")

load_dotenv()
api_key = os.getenv("GROQ_API_KEY") or os.getenv("GROCQ_API_KEY")
print(f"[*] Testing Groq API Key: {api_key[:8]}... (length: {len(api_key) if api_key else 0})")

import groq
client = groq.Groq(api_key=api_key)

tools = [
    {
        "type": "function",
        "function": {
            "name": "create_task",
            "description": "Create a new task with title and estimated duration",
            "parameters": {
                "type": "object",
                "properties": {
                    "title": {"type": "string", "description": "The title of the task"},
                    "duration_minutes": {"type": "integer", "description": "Estimated duration in minutes"}
                },
                "required": ["title"]
            }
        }
    }
]

models_to_test = ["qwen/qwen3.8-27b", "openai/gpt-oss-120b", "openai/gpt-oss-20b"]

for model in models_to_test:
    print(f"\n[*] Testing tool calling on model: {model}")
    try:
        resp = client.chat.completions.create(
            model=model,
            messages=[
                {"role": "system", "content": "You are an intelligent task management assistant. Use the tools provided when requested."},
                {"role": "user", "content": "Please create a task called 'Finish math homework' with duration 45 minutes."}
            ],
            tools=tools,
            tool_choice="auto",
            temperature=0.1
        )
        msg = resp.choices[0].message
        print(f"[+] Response content: {msg.content}")
        print(f"[+] Tool calls: {msg.tool_calls}")
        if msg.tool_calls:
            for tc in msg.tool_calls:
                print(f"    -> Tool function: {tc.function.name}")
                print(f"    -> Tool arguments: {tc.function.arguments}")
    except Exception as e:
        print(f"[-] Error on {model}: {e}")
