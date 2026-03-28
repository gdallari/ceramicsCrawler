from __future__ import annotations

from ceramics_crawler.extraction.claude_client import ClaudeClient
from ceramics_crawler.extraction.extractors import Extractors
from ceramics_crawler.models.competitor import CompetitorConfig
from ceramics_crawler.models.extraction import ExtractionResult
from ceramics_crawler.agents.base import BaseAgent
from datetime import datetime


class ExtractionAgent(BaseAgent):
    """Standalone agent for extracting structured data from pre-fetched text using Claude."""

    def __init__(
        self,
        config: CompetitorConfig,
        client: ClaudeClient | None = None,
    ) -> None:
        super().__init__(config)
        self._extractors = Extractors(client=client)

    async def run(self) -> ExtractionResult:
        # This agent is typically invoked directly with text, not via run()
        return self._empty_result(self.config.base_url)

    async def extract_from_text(
        self,
        text: str,
        source_url: str,
        extraction_types: list[str] | None = None,
    ) -> ExtractionResult:
        types = extraction_types or ["products", "news", "certifications", "prices"]
        result = self._empty_result(source_url)
        result.metadata.started_at = datetime.utcnow()

        if "products" in types:
            products = await self._extractors.extract_products(
                text, self.config.id, self.config.name, source_url
            )
            result.products.extend(products)

        if "news" in types:
            news = await self._extractors.extract_news(
                text, self.config.id, self.config.name, source_url
            )
            result.news.extend(news)

        if "certifications" in types:
            certs = await self._extractors.extract_certifications(
                text, self.config.id, source_url
            )
            result.raw_data.setdefault("certifications", []).extend(certs)

        if "prices" in types:
            prices = await self._extractors.extract_prices(
                text, self.config.id, source_url
            )
            result.raw_data.setdefault("prices", []).extend(prices)

        result.metadata.completed_at = datetime.utcnow()
        return result
