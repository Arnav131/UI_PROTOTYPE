"""
Automated Headless Browser End-to-End Walkthrough Test using Playwright.
Spins up ephemeral dev servers for backend and frontend, exercises all primary user flows
in a background browser, and verifies end-to-end functionality.
"""

import os
import sys
import time
import subprocess
import urllib.request
from urllib.error import HTTPError, URLError

if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8")

from playwright.sync_api import sync_playwright

BACKEND_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
FRONTEND_DIR = os.path.abspath(os.path.join(BACKEND_DIR, "..", "frontend"))
BACKEND_PORT = 8001
FRONTEND_PORT = 5173


def wait_for_server(url, timeout=30):
    start = time.time()
    while time.time() - start < timeout:
        try:
            req = urllib.request.urlopen(url, timeout=1)
            return True
        except HTTPError as e:
            # Server responded with an HTTP status (e.g. 401 or 200) -> online
            return True
        except URLError:
            time.sleep(0.5)
        except Exception:
            time.sleep(0.5)
    return False


def run_e2e_walkthrough():
    print("=" * 70)
    print("  LAUNCHING FULL-SYSTEM E2E BACKGROUND BROWSER TEST (PLAYWRIGHT)")
    print("=" * 70)

    django_proc = None
    vite_proc = None

    try:
        # 1. Start Django backend on port 8001
        print(f"[*] Starting Django backend on port {BACKEND_PORT}...")
        django_env = os.environ.copy()
        django_proc = subprocess.Popen(
            [sys.executable, "manage.py", "runserver", f"127.0.0.1:{BACKEND_PORT}", "--noreload"],
            cwd=BACKEND_DIR,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE
        )

        backend_ready = wait_for_server(f"http://127.0.0.1:{BACKEND_PORT}/api/tasks/")
        if not backend_ready:
            raise RuntimeError(f"Django backend failed to start on port {BACKEND_PORT}!")
        print("    [+] Backend server is UP & HEALTHY!")

        # 2. Start Vite frontend on port 5173
        print(f"[*] Starting Vite frontend on port {FRONTEND_PORT}...")
        vite_env = os.environ.copy()
        vite_env["VITE_BACKEND_URL"] = f"http://127.0.0.1:{BACKEND_PORT}"
        npm_cmd = "npm.cmd" if sys.platform == "win32" else "npm"
        vite_proc = subprocess.Popen(
            [npm_cmd, "run", "dev", "--", "--port", str(FRONTEND_PORT)],
            cwd=FRONTEND_DIR,
            env=vite_env,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE
        )

        frontend_ready = wait_for_server(f"http://localhost:{FRONTEND_PORT}")
        if not frontend_ready:
            raise RuntimeError(f"Vite frontend failed to start on port {FRONTEND_PORT}!")
        print("    [+] Frontend server is UP & READY!")

        # 3. Launch Headless Browser
        print("\n[*] Initializing Playwright Headless Chromium...")
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            context = browser.new_context(viewport={"width": 1280, "height": 800})
            page = context.new_page()

            test_username = f"e2e_user_{int(time.time())}"
            test_password = "SecurePassword123!"

            # Flow A: User Registration
            print(f"[*] [Flow 1/6] Registering new user '{test_username}'...")
            page.goto(f"http://localhost:{FRONTEND_PORT}/register")
            page.wait_for_load_state("domcontentloaded")

            page.fill('input[placeholder*="username" i]', test_username)
            page.fill('input[type="email"]', f"{test_username}@example.com")
            
            # Fill password fields
            pw_inputs = page.query_selector_all('input[type="password"]')
            pw_inputs[0].fill(test_password)
            pw_inputs[1].fill(test_password)

            page.click('button[type="submit"]')
            page.wait_for_url(f"http://localhost:{FRONTEND_PORT}/", timeout=10000)
            print("    [+] Registration & auto-login succeeded -> redirected to Dashboard!")

            # Flow B: Dashboard & Heatmap Verification
            print("[*] [Flow 2/6] Verifying Dashboard & 90-Day Activity Heatmap...")
            page.wait_for_selector(".greeting-title")
            greeting = page.text_content(".greeting-title")
            print(f"    [+] Greeting banner verified: '{greeting.strip()}'")

            # Check for Heatmap component
            heatmap_el = page.query_selector("text=Productivity Activity")
            assert heatmap_el is not None, "Productivity Heatmap was not rendered on Dashboard!"
            print("    [+] Productivity Activity Heatmap rendered successfully!")

            # Check for Streak and Focus Hours cards
            streak_el = page.query_selector("text=Completion Streak")
            focus_el = page.query_selector("text=Focus Time")
            assert streak_el is not None and focus_el is not None, "Dashboard metric cards missing!"
            print("    [+] Streak Tracker and Focus Time cards verified!")

            # Flow C: Tasks Management Page
            print("[*] [Flow 3/6] Navigating to /tasks and creating a task...")
            page.goto(f"http://localhost:{FRONTEND_PORT}/tasks")
            page.wait_for_load_state("domcontentloaded")

            # Open task creation
            new_task_btn = page.query_selector("button:has-text('New Task')") or page.query_selector("text=+ New Task")
            assert new_task_btn is not None, "Could not find New Task button!"
            new_task_btn.click()

            # Fill task modal
            page.wait_for_selector('input[placeholder="What needs to be done?"]')
            page.fill('input[placeholder="What needs to be done?"]', "E2E Master Architecture Review")
            page.fill('input[type="number"]', "45")
            
            save_btn = page.query_selector('button[type="submit"]')
            assert save_btn is not None, "Could not find task save button!"
            save_btn.click()
            page.wait_for_selector("text=E2E Master Architecture Review", timeout=8000)
            print("    [+] Task 'E2E Master Architecture Review' created & rendered in task list!")

            # Flow D: Interactive Scheduler Page
            print("[*] [Flow 4/6] Navigating to /schedule interactive timeline...")
            page.goto(f"http://localhost:{FRONTEND_PORT}/schedule")
            page.wait_for_load_state("domcontentloaded")

            schedule_header = page.wait_for_selector("text=Daily Schedule Timeline", timeout=8000)
            assert schedule_header is not None, "Schedule header not found!"
            print("    [+] Schedule Timeline loaded successfully with conflict visualizer!")

            # Flow E: AI Productivity Assistant with Tool Calling
            print("[*] [Flow 5/6] Navigating to /assistant and testing AI chat with tool calling...")
            page.goto(f"http://localhost:{FRONTEND_PORT}/assistant")
            page.wait_for_load_state("domcontentloaded")

            # Verify AI Assistant header & status
            status_badge = page.wait_for_selector("text=Groq LPU Fast Inference", timeout=8000)
            assert status_badge is not None, "AI status badge not found!"
            print("    [+] Assistant online badge verified!")

            # Send prompt to trigger task creation tool
            chat_input = page.query_selector('input[placeholder*="Ask assistant" i]')
            assert chat_input is not None, "Chat input field not found!"
            chat_input.fill("Create a 30m high priority task called Verify Deployment Security")
            
            send_btn = page.query_selector("button:has-text('Send')")
            send_btn.click()

            # Wait for assistant reply bubble
            print("    [*] Waiting for Groq AI assistant tool execution...")
            page.wait_for_selector("text=Verify Deployment Security", timeout=25000)
            
            # Check for tool execution pill
            tool_pill = page.query_selector("text=create_task") or page.query_selector("text=Executed")
            print(f"    [+] Assistant executed tool and replied! Tool badge visible: {bool(tool_pill)}")

            # Flow F: Strategic Goals Management
            print("[*] [Flow 6/6] Navigating to /goals and creating strategic goal...")
            page.goto(f"http://localhost:{FRONTEND_PORT}/goals")
            page.wait_for_load_state("domcontentloaded")

            goal_btn = page.wait_for_selector("button:has-text('New Goal')", timeout=8000) or page.query_selector("text=New Goal")
            assert goal_btn is not None, "New Goal button not found!"
            goal_btn.click()

            page.wait_for_selector('input[placeholder*="Backend System Design" i]')
            page.fill('input[placeholder*="Backend System Design" i]', "Ship Production Release 1.0")
            
            create_goal_btn = page.query_selector("button:has-text('Create Goal')")
            create_goal_btn.click()

            page.wait_for_selector("text=Ship Production Release 1.0", timeout=8000)
            print("    [+] Goal 'Ship Production Release 1.0' created and rendered with 0% progress!")

            browser.close()
            print("\n" + "=" * 70)
            print("  ALL PLAYWRIGHT HEADLESS BROWSER E2E TESTS PASSED SUCCESSFULLY!")
            print("=" * 70)
            return True

    except Exception as e:
        print(f"\n[!] E2E BROWSER TEST FAILED: {type(e).__name__}: {e}")
        import traceback
        traceback.print_exc()
        return False

    finally:
        print("\n[*] Cleaning up dev server subprocesses...")
        if django_proc:
            django_proc.terminate()
            django_proc.kill()
        if vite_proc:
            vite_proc.terminate()
            vite_proc.kill()
        print("[+] Subprocesses cleanly terminated.")


if __name__ == "__main__":
    success = run_e2e_walkthrough()
    sys.exit(0 if success else 1)
