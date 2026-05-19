from pathlib import Path
from typing import Optional

from app.agent.tools import extract_text, open_url, take_screenshot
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
        add_log(self.run_id, "Task received")
        set_status(self.run_id, RunStatus.running)

        try:
            add_log(self.run_id, "Launching browser")
            self.session = BrowserSession()
            await self.session.start()

            add_log(self.run_id, "Opening example page")
            page = await self.session.new_page()
            await open_url(page, "https://example.com")

            add_log(self.run_id, "Extracting page contents")
            title = await page.title()
            body_text = await extract_text(page)
            preview_text = body_text.strip().replace("\n", " ")

            add_log(self.run_id, f"Title: {title}")
            add_log(self.run_id, f"Page text snippet: {preview_text[:240]}")

            screenshot_path = self.session.screenshot_path_for(self.run_id)
            add_log(self.run_id, "Taking screenshot")
            await take_screenshot(page, str(screenshot_path))
            set_screenshot_path(self.run_id, screenshot_path)
            add_log(self.run_id, "Screenshot saved")

            add_log(self.run_id, "Task completed")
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
