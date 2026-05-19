from typing import Any
from playwright.async_api import Page


async def open_url(page: Page, url: str) -> None:
    await page.goto(url)


async def click(page: Page, selector: str) -> None:
    await page.click(selector)


async def type_text(page: Page, selector: str, text: str) -> None:
    await page.fill(selector, text)


async def extract_text(page: Page) -> str:
    return await page.inner_text("body")


async def take_screenshot(page: Page, path: str) -> None:
    await page.screenshot(path=path, full_page=True)


async def scroll_page(page: Page) -> None:
    await page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
