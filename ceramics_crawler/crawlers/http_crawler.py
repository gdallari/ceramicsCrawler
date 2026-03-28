from __future__ import annotations

import io
from urllib.parse import urlparse

import httpx
import structlog
from tenacity import retry, retry_if_exception_type, stop_after_attempt, wait_exponential

from ceramics_crawler.crawlers.rate_limiter import RateLimiter

logger = structlog.get_logger(__name__)

DEFAULT_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (compatible; CeramicsCrawler/1.0; research bot)"
    ),
    "Accept-Language": "en-US,en;q=0.9,it;q=0.8",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
}


class HttpCrawler:
    def __init__(
        self,
        timeout: int = 30,
        max_retries: int = 3,
        rate_limiter: RateLimiter | None = None,
    ) -> None:
        self._timeout = httpx.Timeout(timeout)
        self._max_retries = max_retries
        self._rate_limiter = rate_limiter or RateLimiter()
        self._client: httpx.AsyncClient | None = None

    async def __aenter__(self) -> "HttpCrawler":
        self._client = httpx.AsyncClient(
            headers=DEFAULT_HEADERS,
            timeout=self._timeout,
            follow_redirects=True,
            http2=True,
        )
        return self

    async def __aexit__(self, *args: object) -> None:
        if self._client:
            await self._client.aclose()

    def _domain(self, url: str) -> str:
        return urlparse(url).netloc

    @retry(
        retry=retry_if_exception_type((httpx.HTTPError, httpx.TimeoutException)),
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        reraise=True,
    )
    async def get(self, url: str) -> str:
        assert self._client, "Use HttpCrawler as async context manager"
        domain = self._domain(url)
        await self._rate_limiter.acquire(domain)
        logger.debug("http.get", url=url)
        response = await self._client.get(url)
        response.raise_for_status()
        return response.text

    @retry(
        retry=retry_if_exception_type((httpx.HTTPError, httpx.TimeoutException)),
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        reraise=True,
    )
    async def download_bytes(self, url: str) -> bytes:
        assert self._client, "Use HttpCrawler as async context manager"
        domain = self._domain(url)
        await self._rate_limiter.acquire(domain)
        logger.debug("http.download", url=url)
        response = await self._client.get(url)
        response.raise_for_status()
        return response.content

    async def get_sitemap(self, base_url: str, sitemap_path: str = "/sitemap.xml") -> str:
        url = base_url.rstrip("/") + sitemap_path
        return await self.get(url)
