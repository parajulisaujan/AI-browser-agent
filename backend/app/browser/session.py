from pathlib import Path
from typing import Any
import asyncio

from app.config import SCREENSHOT_DIR


class SyncPageProxy:
    """Wraps a Selenium WebDriver to provide async-friendly page methods."""

    def __init__(self, driver: Any) -> None:
        self._driver = driver

    async def title(self) -> str:
        loop = asyncio.get_running_loop()
        return await loop.run_in_executor(None, lambda: self._driver.title)

    async def inner_text(self, selector: str) -> str:
        loop = asyncio.get_running_loop()

        def get_text():
            element = self._driver.find_element("css selector", selector)
            return element.text

        return await loop.run_in_executor(None, get_text)

    async def screenshot(self, path: str, full_page: bool = True) -> None:
        loop = asyncio.get_running_loop()

        def save_screenshot():
            self._driver.save_screenshot(path)

        await loop.run_in_executor(None, save_screenshot)

    async def goto(self, url: str) -> None:
        loop = asyncio.get_running_loop()
        await loop.run_in_executor(None, lambda: self._driver.get(url))

    async def click(self, selector: str) -> None:
        loop = asyncio.get_running_loop()

        def click_element():
            element = self._driver.find_element("css selector", selector)
            element.click()

        await loop.run_in_executor(None, click_element)

    async def fill(self, selector: str, text: str) -> None:
        loop = asyncio.get_running_loop()

        def fill_element():
            element = self._driver.find_element("css selector", selector)
            element.clear()
            element.send_keys(text)

        await loop.run_in_executor(None, fill_element)

    async def evaluate(self, script: str) -> Any:
        loop = asyncio.get_running_loop()
        return await loop.run_in_executor(None, lambda: self._driver.execute_script(script))


class BrowserSession:
    """Browser session using Selenium WebDriver (Chrome/Chromium headless).
    Selenium has better subprocess support on Windows compared to Playwright.
    """

    def __init__(self) -> None:
        self._driver = None

    async def start(self) -> None:
        SCREENSHOT_DIR.mkdir(parents=True, exist_ok=True)

        loop = asyncio.get_running_loop()

        def _start_browser():
            from selenium import webdriver
            from selenium.webdriver.chrome.service import Service
            from selenium.webdriver.chrome.options import Options
            from webdriver_manager.chrome import ChromeDriverManager

            chrome_options = Options()
            chrome_options.add_argument("--headless=new")
            chrome_options.add_argument("--no-sandbox")
            chrome_options.add_argument("--disable-dev-shm-usage")
            chrome_options.add_argument("--start-maximized")

            service = Service(ChromeDriverManager().install())
            driver = webdriver.Chrome(service=service, options=chrome_options)
            return driver

        self._driver = await loop.run_in_executor(None, _start_browser)

    async def new_page(self) -> SyncPageProxy:
        if self._driver is None:
            raise RuntimeError("Browser session has not been started")
        return SyncPageProxy(self._driver)

    async def stop(self) -> None:
        loop = asyncio.get_running_loop()

        def _quit_driver():
            if self._driver is not None:
                self._driver.quit()

        await loop.run_in_executor(None, _quit_driver)

    def screenshot_path_for(self, run_id: str) -> Path:
        return SCREENSHOT_DIR / f"{run_id}.png"
