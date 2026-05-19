from dataclasses import dataclass
from typing import Any, Optional

from app.storage.runs import add_log


@dataclass
class BrowserToolResult:
    success: bool
    message: str
    data: Optional[dict[str, Any]] = None


class BrowserTools:
    def __init__(self, run_id: str, page: Any) -> None:
        self.run_id = run_id
        self.page = page

    def _log(self, tool_name: str, message: str, success: bool = True, key: str | None = None, source: str = "tools.py") -> None:
        add_log(self.run_id, f"{tool_name}: {message}", key=key, source=source)

    async def open_url(self, url: str) -> BrowserToolResult:
        try:
            await self.page.goto(url)
            message = f"Opened {url}"
            self._log("open_url", message)
            return BrowserToolResult(success=True, message=message, data={"url": url})
        except Exception as exc:
            message = f"Unable to open URL: {exc}"
            self._log("open_url", message, success=False)
            return BrowserToolResult(success=False, message=message)

    async def extract_text(self) -> BrowserToolResult:
        try:
            text = await self.page.inner_text("body")
            message = "Extracted page text"
            self._log("extract_text", message)
            return BrowserToolResult(success=True, message=message, data={"text": text})
        except Exception as exc:
            message = f"Unable to extract text: {exc}"
            self._log("extract_text", message, success=False)
            return BrowserToolResult(success=False, message=message)

    async def take_screenshot(self, path: str) -> BrowserToolResult:
        try:
            await self.page.screenshot(path=path, full_page=True)
            message = "Screenshot saved"
            self._log("take_screenshot", message, key="screenshot_saved")
            return BrowserToolResult(success=True, message=message, data={"path": path})
        except Exception as exc:
            message = f"Unable to take screenshot: {exc}"
            self._log("take_screenshot", message, success=False)
            return BrowserToolResult(success=False, message=message)

    async def scroll_page(self, direction: str, amount: int = 1000) -> BrowserToolResult:
        direction = direction.lower()
        if direction not in {"up", "down"}:
            message = "Direction must be 'up' or 'down'"
            self._log("scroll_page", message, success=False)
            return BrowserToolResult(success=False, message=message)

        distance = amount if direction == "down" else -amount
        try:
            await self.page.evaluate(f"window.scrollBy(0, {distance})")
            message = f"Scrolled {direction} by {amount}"
            self._log("scroll_page", message)
            return BrowserToolResult(success=True, message=message, data={"direction": direction, "amount": amount})
        except Exception as exc:
            message = f"Unable to scroll page: {exc}"
            self._log("scroll_page", message, success=False)
            return BrowserToolResult(success=False, message=message)

    async def click_element(self, selector: str) -> BrowserToolResult:
        try:
            await self.page.click(selector)
            message = f"Clicked element {selector}"
            self._log("click_element", message)
            return BrowserToolResult(success=True, message=message, data={"selector": selector})
        except Exception as exc:
            message = f"Unable to click element {selector}: {exc}"
            self._log("click_element", message, success=False)
            return BrowserToolResult(success=False, message=message)

    async def type_text(self, selector: str, text: str) -> BrowserToolResult:
        try:
            await self.page.fill(selector, text)
            message = f"Typed text into {selector}"
            self._log("type_text", message)
            return BrowserToolResult(success=True, message=message, data={"selector": selector, "text": text})
        except Exception as exc:
            message = f"Unable to type into {selector}: {exc}"
            self._log("type_text", message, success=False)
            return BrowserToolResult(success=False, message=message)
