from __future__ import annotations

import asyncio
from datetime import datetime

from ceramics_crawler.agents.base import BaseAgent
from ceramics_crawler.agents.document_agent import DocumentAgent
from ceramics_crawler.agents.rss_agent import RssAgent
from ceramics_crawler.agents.web_agent import WebCrawlerAgent
from ceramics_crawler.crawlers.rate_limiter import RateLimiter
from ceramics_crawler.extraction.extractors import Extractors
from ceramics_crawler.models.competitor import CompetitorConfig
from ceramics_crawler.models.extraction import ExtractionResult


class FlorimAgent(BaseAgent):
    """
    Specialized agent for Florim (florim.com).
    Florim is a premium porcelain tile manufacturer — focus on technical specs & sustainability.
    """

    def __init__(self, config: CompetitorConfig) -> None:
        super().__init__(config)
        self._rate_limiter = RateLimiter(default_delay=2.5)
        self._extractors = Extractors()

    async def run(self) -> ExtractionResult:
        self.logger.info("florim_agent.start")

        web_agent = WebCrawlerAgent(
            self.config,
            rate_limiter=self._rate_limiter,
            extractors=self._extractors,
        )
        doc_agent = DocumentAgent(
            self.config,
            rate_limiter=self._rate_limiter,
            extractors=self._extractors,
            max_pdfs=8,
        )
        rss_agent = RssAgent(self.config, rate_limiter=self._rate_limiter)

        web_result, doc_result, rss_result = await asyncio.gather(
            web_agent.run(),
            doc_agent.run(),
            rss_agent.run(),
        )

        merged = ExtractionResult.merge([web_result, doc_result, rss_result])
        merged.metadata.completed_at = datetime.utcnow()
        self.logger.info(
            "florim_agent.done",
            products=len(merged.products),
            news=len(merged.news),
        )
        return merged
