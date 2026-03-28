from __future__ import annotations

from datetime import datetime

import structlog

from ceramics_crawler.agents.base import BaseAgent
from ceramics_crawler.crawlers.http_crawler import HttpCrawler
from ceramics_crawler.crawlers.rate_limiter import RateLimiter
from ceramics_crawler.extraction.extractors import Extractors
from ceramics_crawler.models.competitor import CompetitorConfig
from ceramics_crawler.models.extraction import ExtractionResult
from ceramics_crawler.processors.html_processor import HtmlProcessor


class WebCrawlerAgent(BaseAgent):
    """Crawls competitor web pages and extracts structured data via Claude."""

    def __init__(
        self,
        config: CompetitorConfig,
        rate_limiter: RateLimiter | None = None,
        extractors: Extractors | None = None,
        extraction_types: list[str] | None = None,
    ) -> None:
        super().__init__(config)
        self._rate_limiter = rate_limiter or RateLimiter()
        self._extractors = extractors or Extractors()
        self._html = HtmlProcessor()
        self._extraction_types = extraction_types or ["products", "news", "prices", "certifications"]

    async def run(self) -> ExtractionResult:
        urls = [
            self.config.base_url.rstrip("/") + path
            for path in self.config.targets.product_urls
        ]
        result = self._empty_result(self.config.base_url)
        result.metadata.started_at = datetime.utcnow()

        async with HttpCrawler(rate_limiter=self._rate_limiter) as crawler:
            for url in urls:
                try:
                    html = await crawler.get(url)
                    text = self._html.clean(html)
                    result.metadata.pages_crawled += 1

                    if "products" in self._extraction_types:
                        products = await self._extractors.extract_products(
                            text, self.config.id, self.config.name, url
                        )
                        result.products.extend(products)

                    if "news" in self._extraction_types:
                        news = await self._extractors.extract_news(
                            text, self.config.id, self.config.name, url
                        )
                        result.news.extend(news)

                    if "certifications" in self._extraction_types:
                        certs = await self._extractors.extract_certifications(
                            text, self.config.id, url
                        )
                        result.raw_data.setdefault("certifications", []).extend(certs)

                    if "prices" in self._extraction_types:
                        prices = await self._extractors.extract_prices(
                            text, self.config.id, url
                        )
                        result.raw_data.setdefault("prices", []).extend(prices)

                except Exception as exc:
                    self.logger.error("web_agent.page_error", url=url, error=str(exc))
                    result.metadata.errors.append(f"{url}: {exc}")

        result.metadata.completed_at = datetime.utcnow()
        self.logger.info(
            "web_agent.done",
            pages=result.metadata.pages_crawled,
            products=len(result.products),
            news=len(result.news),
        )
        return result

    async def crawl_page(self, url: str, crawler: HttpCrawler) -> str:
        html = await crawler.get(url)
        return self._html.clean(html)
