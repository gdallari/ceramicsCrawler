from __future__ import annotations

from datetime import datetime

from ceramics_crawler.agents.base import BaseAgent
from ceramics_crawler.crawlers.http_crawler import HttpCrawler
from ceramics_crawler.crawlers.rate_limiter import RateLimiter
from ceramics_crawler.extraction.extractors import Extractors
from ceramics_crawler.models.competitor import CompetitorConfig
from ceramics_crawler.models.extraction import ExtractionResult
from ceramics_crawler.processors.html_processor import HtmlProcessor
from ceramics_crawler.processors.pdf_processor import PdfProcessor


class DocumentAgent(BaseAgent):
    """Downloads and processes PDF documents (catalogs, price lists, technical sheets)."""

    def __init__(
        self,
        config: CompetitorConfig,
        rate_limiter: RateLimiter | None = None,
        extractors: Extractors | None = None,
        max_pdfs: int = 10,
    ) -> None:
        super().__init__(config)
        self._rate_limiter = rate_limiter or RateLimiter()
        self._extractors = extractors or Extractors()
        self._html = HtmlProcessor()
        self._pdf = PdfProcessor()
        self._max_pdfs = max_pdfs

    async def run(self) -> ExtractionResult:
        result = self._empty_result(self.config.base_url, source_type="pdf")
        result.metadata.started_at = datetime.utcnow()

        if not self.config.targets.catalog_page:
            result.metadata.completed_at = datetime.utcnow()
            return result

        catalog_url = self.config.base_url.rstrip("/") + self.config.targets.catalog_page

        async with HttpCrawler(rate_limiter=self._rate_limiter) as crawler:
            # 1. Fetch catalog/download page
            try:
                html = await crawler.get(catalog_url)
                result.metadata.pages_crawled += 1
                pdf_links = self._html.extract_pdf_links(html, catalog_url)
                self.logger.info("document_agent.found_pdfs", count=len(pdf_links), url=catalog_url)
            except Exception as exc:
                self.logger.error("document_agent.catalog_page_error", url=catalog_url, error=str(exc))
                result.metadata.errors.append(str(exc))
                result.metadata.completed_at = datetime.utcnow()
                return result

            # 2. Process each PDF (up to max_pdfs)
            for pdf_url in pdf_links[: self._max_pdfs]:
                try:
                    pdf_bytes = await crawler.download_bytes(pdf_url)
                    text = self._pdf.extract_text(pdf_bytes)
                    result.metadata.pdfs_processed += 1

                    if not text.strip():
                        continue

                    products = await self._extractors.extract_products(
                        text, self.config.id, self.config.name, pdf_url
                    )
                    result.products.extend(products)

                    prices = await self._extractors.extract_prices(
                        text, self.config.id, pdf_url
                    )
                    result.raw_data.setdefault("prices", []).extend(prices)

                    certs = await self._extractors.extract_certifications(
                        text, self.config.id, pdf_url
                    )
                    result.raw_data.setdefault("certifications", []).extend(certs)

                except Exception as exc:
                    self.logger.error("document_agent.pdf_error", url=pdf_url, error=str(exc))
                    result.metadata.errors.append(f"{pdf_url}: {exc}")

        result.metadata.completed_at = datetime.utcnow()
        self.logger.info(
            "document_agent.done",
            pdfs=result.metadata.pdfs_processed,
            products=len(result.products),
        )
        return result
