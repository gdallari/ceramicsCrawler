from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field

from ceramics_crawler.models.news import NewsItem
from ceramics_crawler.models.product import Product, ProductCollection


class ExtractionMetadata(BaseModel):
    competitor_id: str
    source_url: str
    source_type: Literal["web", "pdf", "rss", "sitemap"]
    started_at: datetime
    completed_at: datetime | None = None
    pages_crawled: int = 0
    pdfs_processed: int = 0
    tokens_used: int = 0
    errors: list[str] = Field(default_factory=list)

    @property
    def duration_seconds(self) -> float | None:
        if self.completed_at:
            return (self.completed_at - self.started_at).total_seconds()
        return None


class ExtractionResult(BaseModel):
    metadata: ExtractionMetadata
    products: list[Product] = Field(default_factory=list)
    collections: list[ProductCollection] = Field(default_factory=list)
    news: list[NewsItem] = Field(default_factory=list)
    raw_data: dict[str, Any] = Field(default_factory=dict)

    @classmethod
    def merge(cls, results: list["ExtractionResult"]) -> "ExtractionResult":
        if not results:
            raise ValueError("Cannot merge empty list of results")
        base = results[0]
        for r in results[1:]:
            base.products.extend(r.products)
            base.collections.extend(r.collections)
            base.news.extend(r.news)
            base.metadata.pages_crawled += r.metadata.pages_crawled
            base.metadata.pdfs_processed += r.metadata.pdfs_processed
            base.metadata.tokens_used += r.metadata.tokens_used
            base.metadata.errors.extend(r.metadata.errors)
        return base

    @property
    def total_items(self) -> int:
        return len(self.products) + len(self.collections) + len(self.news)
