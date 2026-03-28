from __future__ import annotations

import structlog
from playwright.async_api import Browser, BrowserContext, Page, async_playwright

from ceramics_crawler.crawlers.rate_limiter import RateLimiter

logger = structlog.get_logger(__name__)


class BrowserCrawler:
    """Playwright-based crawler for JavaScript-heavy pages."""

    def __init__(
        self,
        browser_type: str = "chromium",
        headless: bool = True,
        rate_limiter: RateLimiter | None = None,
        timeout: int = 30_000,
    ) -> None:
        self._browser_type = browser_type
        self._headless = headless
        self._rate_limiter = rate_limiter or RateLimiter()
        self._timeout = timeout
        self._browser: Browser | None = None
        self._context: BrowserContext | None = None
        self._playwright = None

    async def __aenter__(self) -> "BrowserCrawler":
        self._playwright = await async_playwright().start()
        browser_launcher = getattr(self._playwright, self._browser_type)
        self._browser = await browser_launcher.launch(headless=self._headless)
        self._context = await self._browser.new_context(
            user_agent="Mozilla/5.0 (compatible; CeramicsCrawler/1.0; research bot)",
            locale="en-US",
        )
        self._context.set_default_timeout(self._timeout)
        return self

    async def __aexit__(self, *args: object) -> None:
        if self._context:
            await self._context.close()
        if self._browser:
            await self._browser.close()
        if self._playwright:
            await self._playwright.stop()

    async def get(self, url: str) -> str:
        assert self._context, "Use BrowserCrawler as async context manager"
        from urllib.parse import urlparse
        domain = urlparse(url).netloc
        await self._rate_limiter.acquire(domain)
        logger.debug("browser.get", url=url)
        page: Page = await self._context.new_page()
        try:
            await page.goto(url, wait_until="networkidle")
            content = await page.content()
            return content
        finally:
            await page.close()

    async def get_text(self, url: str) -> str:
        html = await self.get(url)
        from ceramics_crawler.processors.html_processor import HtmlProcessor
        return HtmlProcessor().clean(html)
