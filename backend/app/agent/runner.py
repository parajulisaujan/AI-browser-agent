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

            add_log(self.run_id, "Opening example page", key="opening_example_page", source="runner.py")
            page = await self.session.new_page()
            tools = BrowserTools(run_id=self.run_id, page=page)

            open_result = await tools.open_url("https://example.com")
            if not open_result.success:
                raise RuntimeError(open_result.message)

            add_log(self.run_id, "Extracting page contents", key="extracting_page_contents", source="runner.py")
            title = await page.title()
            text_result = await tools.extract_text()
            if not text_result.success or text_result.data is None:
                raise RuntimeError(text_result.message)

            preview_text = text_result.data.get("text", "").strip().replace("\n", " ")
            add_log(self.run_id, f"Title: {title}", source="runner.py")
            add_log(self.run_id, f"Page text snippet: {preview_text[:240]}", source="runner.py")

            screenshot_path = self.session.screenshot_path_for(self.run_id)
            add_log(self.run_id, "Taking screenshot", key="taking_screenshot", source="runner.py")
            screenshot_result = await tools.take_screenshot(str(screenshot_path))
            if not screenshot_result.success:
                raise RuntimeError(screenshot_result.message)

            set_screenshot_path(self.run_id, screenshot_path)

            add_log(self.run_id, "Task completed", key="task_completed", source="runner.py")
            set_status(self.run_id, RunStatus.completed)
        except Exception as exc:  # noqa: BLE001
            import traceback

            tb = traceback.format_exc()
            add_log(self.run_id, f"Task failed: {exc!r}")
            add_log(self.run_id, f"Traceback:\n{tb}")
            set_status(self.run_id, RunStatus.failed)
        finally:
            if self.session is not None:
                await self.session.stop()
