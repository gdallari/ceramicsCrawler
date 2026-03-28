from __future__ import annotations

import csv
import json
from pathlib import Path

import structlog

from ceramics_crawler.storage.database import Database

logger = structlog.get_logger(__name__)

PRODUCT_FIELDS = [
    "id", "competitor_id", "competitor_name", "name", "collection", "series",
    "format", "thickness", "finish", "material", "color", "price_eur",
    "certifications_json", "technical_specs_json", "source_url", "extracted_at",
]

NEWS_FIELDS = [
    "id", "competitor_id", "competitor_name", "title", "summary",
    "published_at", "source_url", "source_type", "tags_json", "extracted_at",
]

PRICE_FIELDS = [
    "id", "competitor_id", "product_name", "format", "finish",
    "price_eur", "price_unit", "price_type", "valid_from", "valid_until",
    "source_url", "extracted_at",
]

CERTIFICATION_FIELDS = [
    "id", "competitor_id", "product_name", "collection",
    "certifications_json", "technical_specs_json", "source_url", "extracted_at",
]


class CsvExporter:
    def __init__(self, db: Database, export_path: Path) -> None:
        self._db = db
        self._export_path = export_path
        self._export_path.mkdir(parents=True, exist_ok=True)

    async def export_products(self, competitor_id: str | None = None) -> Path:
        return await self._export("products", PRODUCT_FIELDS, competitor_id)

    async def export_news(self, competitor_id: str | None = None) -> Path:
        return await self._export("news_items", NEWS_FIELDS, competitor_id)

    async def export_prices(self, competitor_id: str | None = None) -> Path:
        return await self._export("prices", PRICE_FIELDS, competitor_id)

    async def export_certifications(self, competitor_id: str | None = None) -> Path:
        return await self._export("certifications", CERTIFICATION_FIELDS, competitor_id)

    async def _export(self, table: str, fields: list[str], competitor_id: str | None) -> Path:
        suffix = f"_{competitor_id}" if competitor_id else "_all"
        filepath = self._export_path / f"{table}{suffix}.csv"
        rows = await self._db.fetch_all(table, competitor_id)
        with open(filepath, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
            writer.writeheader()
            writer.writerows(rows)
        logger.info("csv.exported", table=table, path=str(filepath), rows=len(rows))
        return filepath
