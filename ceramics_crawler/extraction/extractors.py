from __future__ import annotations

import hashlib
import json
from datetime import datetime
from typing import Any

import structlog

from ceramics_crawler.extraction.claude_client import ClaudeClient
from ceramics_crawler.extraction.prompts import (
    CERTIFICATION_EXTRACTION_PROMPT,
    NEWS_EXTRACTION_PROMPT,
    PRICE_EXTRACTION_PROMPT,
    PRODUCT_EXTRACTION_PROMPT,
    SYSTEM_CERAMICS_EXPERT,
)
from ceramics_crawler.models.news import NewsItem
from ceramics_crawler.models.product import Product, ProductCollection
from ceramics_crawler.processors.text_chunker import TextChunker

logger = structlog.get_logger(__name__)


def _make_id(competitor_id: str, text: str) -> str:
    return f"{competitor_id}:{hashlib.md5(text.encode()).hexdigest()[:10]}"


def _parse_json(raw: str) -> dict[str, Any]:
    raw = raw.strip()
    # Strip markdown fences if model added them despite instructions
    if raw.startswith("```"):
        raw = raw.split("```")[1]
        if raw.startswith("json"):
            raw = raw[4:]
    return json.loads(raw.strip())


class Extractors:
    def __init__(self, client: ClaudeClient | None = None, max_tokens: int = 4096) -> None:
        self._client = client or ClaudeClient.get_instance()
        self._chunker = TextChunker()
        self._max_tokens = max_tokens

    async def extract_products(
        self,
        text: str,
        competitor_id: str,
        competitor_name: str,
        source_url: str,
    ) -> list[Product]:
        chunks = self._chunker.chunk(text)
        all_products: list[Product] = []
        for i, chunk in enumerate(chunks):
            logger.debug("extractors.products", competitor=competitor_id, chunk=i + 1, total=len(chunks))
            try:
                raw = await self._client.extract(
                    PRODUCT_EXTRACTION_PROMPT,
                    chunk,
                    max_tokens=self._max_tokens,
                    system=SYSTEM_CERAMICS_EXPERT,
                )
                data = _parse_json(raw)
                for p in data.get("products", []):
                    product = Product(
                        id=_make_id(competitor_id, p.get("name", "") + p.get("format", "")),
                        competitor_id=competitor_id,
                        competitor_name=competitor_name,
                        name=p.get("name", ""),
                        collection=p.get("collection"),
                        series=p.get("series"),
                        format=p.get("format"),
                        thickness=p.get("thickness"),
                        finish=p.get("finish"),
                        material=p.get("material"),
                        color=p.get("color"),
                        price_eur=p.get("price_eur"),
                        certifications=p.get("certifications", []),
                        technical_specs=p.get("technical_specs", {}),
                        image_urls=p.get("image_urls", []),
                        source_url=p.get("source_url") or source_url,
                    )
                    all_products.append(product)
            except Exception as exc:
                logger.error("extractors.products.error", competitor=competitor_id, error=str(exc))
        return all_products

    async def extract_news(
        self,
        text: str,
        competitor_id: str,
        competitor_name: str,
        source_url: str,
    ) -> list[NewsItem]:
        chunks = self._chunker.chunk(text)
        all_news: list[NewsItem] = []
        for i, chunk in enumerate(chunks):
            logger.debug("extractors.news", competitor=competitor_id, chunk=i + 1, total=len(chunks))
            try:
                raw = await self._client.extract(
                    NEWS_EXTRACTION_PROMPT,
                    chunk,
                    max_tokens=self._max_tokens,
                    system=SYSTEM_CERAMICS_EXPERT,
                )
                data = _parse_json(raw)
                for n in data.get("news", []):
                    published_at = None
                    if n.get("published_at"):
                        try:
                            published_at = datetime.fromisoformat(n["published_at"].replace("Z", "+00:00"))
                        except ValueError:
                            pass
                    item = NewsItem(
                        id=_make_id(competitor_id, n.get("title", "") + n.get("source_url", "")),
                        competitor_id=competitor_id,
                        competitor_name=competitor_name,
                        title=n.get("title", ""),
                        summary=n.get("summary"),
                        content=n.get("content", ""),
                        published_at=published_at,
                        source_url=n.get("source_url") or source_url,
                        source_type="web",
                        tags=n.get("tags", []),
                    )
                    all_news.append(item)
            except Exception as exc:
                logger.error("extractors.news.error", competitor=competitor_id, error=str(exc))
        return all_news

    async def extract_prices(
        self,
        text: str,
        competitor_id: str,
        source_url: str,
    ) -> list[dict[str, Any]]:
        chunks = self._chunker.chunk(text)
        all_prices: list[dict[str, Any]] = []
        for chunk in chunks:
            try:
                raw = await self._client.extract(
                    PRICE_EXTRACTION_PROMPT,
                    chunk,
                    max_tokens=self._max_tokens,
                    system=SYSTEM_CERAMICS_EXPERT,
                )
                data = _parse_json(raw)
                for price in data.get("prices", []):
                    price["competitor_id"] = competitor_id
                    price["source_url"] = source_url
                    all_prices.append(price)
            except Exception as exc:
                logger.error("extractors.prices.error", competitor=competitor_id, error=str(exc))
        return all_prices

    async def extract_certifications(
        self,
        text: str,
        competitor_id: str,
        source_url: str,
    ) -> list[dict[str, Any]]:
        chunks = self._chunker.chunk(text)
        all_certs: list[dict[str, Any]] = []
        for chunk in chunks:
            try:
                raw = await self._client.extract(
                    CERTIFICATION_EXTRACTION_PROMPT,
                    chunk,
                    max_tokens=self._max_tokens,
                    system=SYSTEM_CERAMICS_EXPERT,
                )
                data = _parse_json(raw)
                for cert in data.get("certifications", []):
                    cert["competitor_id"] = competitor_id
                    cert["source_url"] = source_url
                    all_certs.append(cert)
            except Exception as exc:
                logger.error("extractors.certifications.error", competitor=competitor_id, error=str(exc))
        return all_certs
