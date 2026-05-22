from pathlib import Path
from typing import Optional

from app.agent.tools import BrowserTools
from app.browser.session import BrowserSession
from app.schemas import RunStatus
from app.services.openai_service import OpenAIService
from app.storage.runs import add_log, set_screenshot_path, set_status


class AgentRunner:
    def __init__(self, run_id: str, task: str) -> None:
        self.run_id = run_id
        self.task = task
        self.openai = OpenAIService()
        self.session: Optional[BrowserSession] = None

    async def run(self) -> None:
        add_log(self.run_id, "Task received", key="task_received", source="runner.py")
        set_status(self.run_id, RunStatus.running)

        try:
            add_log(self.run_id, "Launching browser", key="launching_browser", source="runner.py")
            self.session = BrowserSession()
            await self.session.start()

            add_log(self.run_id, "Opening initial page", key="opening_example_page", source="runner.py")
            page = await self.session.new_page()
            tools = BrowserTools(run_id=self.run_id, page=page)

            # Start by opening example.com as a neutral starting point
            open_result = await tools.open_url("https://example.com")
            if not open_result.success:
                raise RuntimeError(open_result.message)

            # Gather initial observation
            title = await page.title()
            text_result = await tools.extract_text()
            if not text_result.success or text_result.data is None:
                preview_text = ""
            else:
                preview_text = text_result.data.get("text", "").strip().replace("\n", " ")

            add_log(self.run_id, f"Title: {title}", source="runner.py")
            add_log(self.run_id, f"Page text snippet: {preview_text[:240]}", source="runner.py")

            # If OpenAI API is configured, run a small planning loop. Otherwise, fallback to fixed behavior.
            max_steps = 6
            allowed_actions = {
                "open_url": "Open a URL (args: {\"url\": string})",
                "extract_text": "Extract text from the current page (args: {})",
                "take_screenshot": "Take a screenshot (args: {\"path\": string})",
                "scroll_page": "Scroll the page (args: {\"direction\": \"up\"|\"down\", \"amount\": int})",
                "complete": "Finish with a final answer (args: {\"final_answer\": string})",
            }

            # Basic safety: do not attempt sensitive operations
            forbidden_keywords = ["login", "password", "credit", "payment", "checkout", "apply", "submit"]
            if any(k in self.task.lower() for k in forbidden_keywords):
                add_log(self.run_id, "Human approval mode is not implemented yet for this action.", source="runner.py")
                set_status(self.run_id, RunStatus.failed)
                return

            try:
                step_observation = f"Title: {title}\nSnippet: {preview_text[:800]}"
                for step in range(max_steps):
                    try:
                        plan = await self.openai.plan_action(self.task, step_observation, allowed_actions)
                    except RuntimeError:
                        # API key missing — fall back to simple scripted behavior
                        plan = None
                        break
                    except Exception as exc:  # parse/validation error from OpenAI
                        add_log(self.run_id, f"LLM planning error: {exc}", source="runner.py")
                        break

                    if not plan:
                        break

                    action = plan.get("action")
                    args = plan.get("args", {})
                    reason = plan.get("reason", "")

                    add_log(self.run_id, f"Planner chose action: {action} ({reason})", source="runner.py")

                    if action == "complete":
                        final = args.get("final_answer", "")
                        add_log(self.run_id, f"Final answer: {final}", source="runner.py")
                        set_status(self.run_id, RunStatus.completed)
                        set_screenshot_path(self.run_id, self.session.screenshot_path_for(self.run_id))
                        return

                    if action not in allowed_actions:
                        add_log(self.run_id, f"Rejected action from planner: {action}", source="runner.py")
                        break

                    # Execute supported tools
                    if action == "open_url":
                        url = args.get("url")
                        if not url:
                            add_log(self.run_id, "open_url missing 'url' arg", source="runner.py")
                            break
                        res = await tools.open_url(url)
                        if not res.success:
                            add_log(self.run_id, f"open_url failed: {res.message}", source="runner.py")
                            break

                    elif action == "extract_text":
                        res = await tools.extract_text()
                        if res.success and res.data:
                            text = res.data.get("text", "")
                            step_observation = f"Extracted text snippet: {text[:800]}"

                    elif action == "take_screenshot":
                        path = self.session.screenshot_path_for(self.run_id)
                        res = await tools.take_screenshot(str(path))
                        if res.success:
                            set_screenshot_path(self.run_id, path)

                    elif action == "scroll_page":
                        direction = args.get("direction", "down")
                        amount = int(args.get("amount", 1000))
                        res = await tools.scroll_page(direction, amount)
                        if res.success and res.data:
                            # update observation after scroll
                            t = await tools.extract_text()
                            if t.success and t.data:
                                step_observation = f"After scroll snippet: {t.data.get('text','')[:800]}"

                # If LLM not used or loop ended without completion, perform a conservative default run
                add_log(self.run_id, "Taking screenshot", key="taking_screenshot", source="runner.py")
                screenshot_path = self.session.screenshot_path_for(self.run_id)
                screenshot_result = await tools.take_screenshot(str(screenshot_path))
                if screenshot_result.success:
                    set_screenshot_path(self.run_id, screenshot_path)

                add_log(self.run_id, "Task completed", key="task_completed", source="runner.py")
                set_status(self.run_id, RunStatus.completed)
            except Exception as exc:
                raise
        except Exception as exc:  # noqa: BLE001
            import traceback

            tb = traceback.format_exc()
            add_log(self.run_id, f"Task failed: {exc!r}")
            add_log(self.run_id, f"Traceback:\n{tb}")
            set_status(self.run_id, RunStatus.failed)
        finally:
            if self.session is not None:
                await self.session.stop()
