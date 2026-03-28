from __future__ import annotations

from datetime import datetime

from ceramics_crawler.agents.base import BaseAgent
from ceramics_crawler.crawlers.http_crawler import HttpCrawler
from ceramics_crawler.crawlers.rate_limiter import RateLimiter
from ceramics_crawler.models.competitor import CompetitorConfig
from ceramics_crawler.models.extraction import ExtractionResult
from ceramics_crawler.processors.rss_processor import RssProcessor


class RssAgent(BaseAgent):
    """Reads RSS/Atom feeds and sitemap XML to extract news and URLs."""

    def __init__(
        self,
        config: CompetitorConfig,
        rate_limiter: RateLimiter | None = None,
    ) -> None:
        super().__init__(config)
        self._rate_limiter = rate_limiter or RateLimiter()
        self._processor = RssProcessor()

    async def run(self) -> ExtractionResult:
        result = self._empty_result(self.config.base_url, source_type="rss")
        result.metadata.started_at = datetime.utcnow()

        feeds = self.config.targets.rss_feeds
        if not feeds:
            result.metadata.completed_at = datetime.utcnow()
            return result

        async with HttpCrawler(rate_limiter=self._rate_limiter) as crawler:
            for feed_url in feeds:
                try:
                    # Handle relative feed URLs
                    if feed_url.startswith("/"):
                        feed_url = self.config.base_url.rstrip("/") + feed_url
                    raw = await crawler.get(feed_url)
                    items = self._processor.parse(
                        feed_url, raw, self.config.id, self.config.name
                    )
                    result.news.extend(items)
                    result.metadata.pages_crawled += 1
                    self.logger.info("rss_agent.feed_done", url=feed_url, items=len(items))
                except Exception as exc:
                    self.logger.error("rss_agent.feed_error", url=feed_url, error=str(exc))
                    result.metadata.errors.append(f"{feed_url}: {exc}")

        result.metadata.completed_at = datetime.utcnow()
        self.logger.info("rss_agent.done", total_news=len(result.news))
        return result
