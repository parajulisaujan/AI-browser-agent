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
        # Per-run agent state
        self.state: dict = {
            "current_url": None,
            "page_title": None,
            "last_extracted_text": None,
            "completed_actions": [],
            "action_history": [],
        }
        self._last_action = None
        self._last_args = None
        self._repeat_count = 0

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
                # Start on example.com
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
                add_log(self.run_id, "AI planning enabled", source="runner.py")
                # initialize state from initial page
                self.state["current_url"] = "https://example.com"
                self.state["page_title"] = title
                if preview_text:
                    self.state["last_extracted_text"] = preview_text
                    self.state["completed_actions"].append("extract_text")
                    self.state["action_history"].append({"action": "extract_text", "args": {}})

                def build_observation():
                    parts = [f"User task: {self.task}"]
                    if self.state.get("current_url"):
                        parts.append(f"Current URL: {self.state['current_url']}")
                    if self.state.get("page_title"):
                        parts.append(f"Page title: {self.state['page_title']}")
                    parts.append(f"Completed actions: {self.state.get('completed_actions', [])}")
                    last_text = self.state.get("last_extracted_text")
                    parts.append(f"Latest extracted text snippet: {last_text[:800] if last_text else ''}")
                    parts.append(f"Screenshot present: {bool(self.session and self.session.screenshot_path_for(self.run_id))}")
                    parts.append("When summarizing, if text is available, return a 'complete' action with final_answer."
                                 " Do not repeat 'extract_text' if text already exists.")
                    return "\n".join(parts)

                # initial observation
                step_observation = build_observation()

                def format_final_answer(value: object) -> str:
                    if isinstance(value, dict):
                        title = value.get("title") or value.get("page_title") or ""
                        text = value.get("text") or value.get("content") or value.get("summary") or ""
                        if title and text:
                            return f"Title: {title}. Text: {text}"
                        if title:
                            return f"Title: {title}"
                        if text:
                            return f"Text: {text}"
                        return str(value)

                    if isinstance(value, (list, tuple)):
                        return "; ".join(str(item) for item in value)

                    if value is None:
                        return ""

                    return str(value)

                async def finalize_completion(final_answer: object) -> None:
                    resolved_final_answer = format_final_answer(final_answer)
                    if not resolved_final_answer:
                        title_text = self.state.get("page_title") or title if 'title' in locals() else None
                        text = self.state.get("last_extracted_text")
                        if text:
                            snippet = text.strip().replace("\n", " ")[:1000]
                            if "summarize" in self.task.lower() or any(k in self.task.lower() for k in ["what does it say", "explain"]):
                                resolved_final_answer = f"This page explains: {snippet}"
                            else:
                                resolved_final_answer = f"Title: {title_text or ''}. Text: {snippet}"
                        else:
                            resolved_final_answer = f"Result for task: {self.task}. Page title: {title_text or 'unknown'}."

                    add_log(self.run_id, f"Final answer: {resolved_final_answer}", source="runner.py")

                    screenshot_path = self.session.screenshot_path_for(self.run_id)
                    if not screenshot_path.exists():
                        add_log(self.run_id, "Taking screenshot", key="taking_screenshot", source="runner.py")
                        ss_res = await tools.take_screenshot(str(screenshot_path))
                        if ss_res.success:
                            set_screenshot_path(self.run_id, screenshot_path)
                        else:
                            add_log(self.run_id, f"take_screenshot failed: {ss_res.message}", source="runner.py")

                    add_log(self.run_id, "Task completed", key="task_completed", source="runner.py")
                    set_status(self.run_id, RunStatus.completed)

                for step in range(max_steps):
                    try:
                        add_log(self.run_id, f"AI planning step {step + 1}", source="runner.py")
                        plan = await self.openai.plan_action(self.task, step_observation, allowed_actions)
                    except RuntimeError as e:
                        # API key missing — log it clearly and fall back
                        add_log(self.run_id, f"OpenAI API not configured: {e}", source="runner.py")
                        add_log(self.run_id, "Using fallback demo flow.", source="runner.py")
                        plan = None
                        break
                    except ValueError as e:
                        # JSON parse, validation, or action validation error
                        add_log(self.run_id, f"OpenAI response error: {e}", source="runner.py")
                        plan = None
                        break
                    except Exception as exc:  # Other SDK or network errors
                        add_log(self.run_id, f"OpenAI planning error: {type(exc).__name__}: {exc}", source="runner.py")
                        plan = None
                        break

                    if not plan:
                        break

                    action = plan.get("action")
                    args = plan.get("args", {})
                    reason = plan.get("reason", "")

                    # Anti-repeat guard: detect same action+args repeatedly
                    if action == self._last_action and args == (self._last_args or {}):
                        self._repeat_count += 1
                    else:
                        self._repeat_count = 0
                    self._last_action = action
                    self._last_args = args

                    add_log(self.run_id, f"Selected action: {action}", source="runner.py")
                    add_log(self.run_id, f"Reason: {reason}", source="runner.py")

                    # If the planner is stuck repeating the same action and we already have text, force completion
                    if self._repeat_count >= 2:
                        if self.state.get("last_extracted_text"):
                            add_log(self.run_id, f"Planner repeated action {action} {self._repeat_count} times; forcing completion.", source="runner.py")
                            final = self.state["last_extracted_text"][:2000]
                            await finalize_completion(final)
                            return
                        else:
                            add_log(self.run_id, f"Planner repeated action {action} {self._repeat_count} times with no extracted text; failing.", source="runner.py")
                            set_status(self.run_id, RunStatus.failed)
                            return

                    if action == "complete":
                        try:
                            final = args.get("final_answer", "") if isinstance(args, dict) else ""
                            await finalize_completion(final)
                            return
                        except Exception as e:
                            add_log(self.run_id, f"Complete action error: {type(e).__name__}: {e}", source="runner.py")
                            set_status(self.run_id, RunStatus.failed)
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
                        add_log(self.run_id, f"Tool result: {res.message}", source="runner.py")
                        if not res.success:
                            break
                        # update state
                        self.state["current_url"] = url
                        self.state["page_title"] = await page.title()
                        self.state["action_history"].append({"action": "open_url", "args": {"url": url}})
                        if "open_url" not in self.state["completed_actions"]:
                            self.state["completed_actions"].append("open_url")

                    elif action == "extract_text":
                        res = await tools.extract_text()
                        if res.success and res.data:
                            text = res.data.get("text", "")
                            # save into agent memory
                            self.state["last_extracted_text"] = text
                            self.state["page_title"] = await page.title()
                            self.state["action_history"].append({"action": "extract_text", "args": {}})
                            if "extract_text" not in self.state["completed_actions"]:
                                self.state["completed_actions"].append("extract_text")
                            step_observation = build_observation()
                            add_log(self.run_id, "Tool result: Extracted page text", source="runner.py")
                            add_log(self.run_id, f"Title: {self.state['page_title']}", source="runner.py")
                            add_log(self.run_id, f"Page text snippet: {text[:240]}", source="runner.py")
                            # Task-specific rule: if task asks to summarize/extraction, complete now
                            summary_keywords = ["summarize", "explain", "what does it say", "extract title", "extract the page title", "extract the page text"]
                            if any(k in self.task.lower() for k in summary_keywords):
                                add_log(self.run_id, "Planner heuristic: task requests summary/extraction and text is available; completing.", source="runner.py")
                                final = text[:2000]
                                await finalize_completion(final)
                                return

                    elif action == "take_screenshot":
                        path = self.session.screenshot_path_for(self.run_id)
                        res = await tools.take_screenshot(str(path))
                        if res.success:
                            set_screenshot_path(self.run_id, path)
                            add_log(self.run_id, "Tool result: Screenshot saved", source="runner.py")

                    elif action == "scroll_page":
                        direction = args.get("direction", "down")
                        amount = int(args.get("amount", 1000))
                        res = await tools.scroll_page(direction, amount)
                        if res.success and res.data:
                            # update observation after scroll
                            t = await tools.extract_text()
                            if t.success and t.data:
                                self.state["last_extracted_text"] = t.data.get('text','')
                                step_observation = build_observation()
                            add_log(self.run_id, f"Tool result: Scrolled {direction}", source="runner.py")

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
