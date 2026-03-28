from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

import aiosqlite
import structlog

from ceramics_crawler.models.extraction import ExtractionResult
from ceramics_crawler.models.news import NewsItem
from ceramics_crawler.models.product import Product

logger = structlog.get_logger(__name__)

SCHEMA = """
CREATE TABLE IF NOT EXISTS competitors (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    base_url TEXT NOT NULL,
    last_crawled_at TEXT
);

CREATE TABLE IF NOT EXISTS products (
    id TEXT PRIMARY KEY,
    competitor_id TEXT NOT NULL,
    competitor_name TEXT NOT NULL,
    name TEXT NOT NULL,
    collection TEXT,
    series TEXT,
    format TEXT,
    thickness TEXT,
    finish TEXT,
    material TEXT,
    color TEXT,
    price_eur REAL,
    certifications_json TEXT DEFAULT '[]',
    technical_specs_json TEXT DEFAULT '{}',
    image_urls_json TEXT DEFAULT '[]',
    source_url TEXT,
    extracted_at TEXT NOT NULL,
    FOREIGN KEY (competitor_id) REFERENCES competitors(id)
);

CREATE TABLE IF NOT EXISTS news_items (
    id TEXT PRIMARY KEY,
    competitor_id TEXT NOT NULL,
    competitor_name TEXT NOT NULL,
    title TEXT NOT NULL,
    summary TEXT,
    content TEXT NOT NULL,
    published_at TEXT,
    source_url TEXT,
    source_type TEXT DEFAULT 'web',
    tags_json TEXT DEFAULT '[]',
    extracted_at TEXT NOT NULL,
    FOREIGN KEY (competitor_id) REFERENCES competitors(id)
);

CREATE TABLE IF NOT EXISTS prices (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    competitor_id TEXT NOT NULL,
    product_name TEXT,
    format TEXT,
    finish TEXT,
    price_eur REAL,
    price_unit TEXT,
    price_type TEXT,
    valid_from TEXT,
    valid_until TEXT,
    source_url TEXT,
    extracted_at TEXT NOT NULL,
    FOREIGN KEY (competitor_id) REFERENCES competitors(id)
);

CREATE TABLE IF NOT EXISTS certifications (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    competitor_id TEXT NOT NULL,
    product_name TEXT,
    collection TEXT,
    certifications_json TEXT DEFAULT '[]',
    technical_specs_json TEXT DEFAULT '{}',
    source_url TEXT,
    extracted_at TEXT NOT NULL,
    FOREIGN KEY (competitor_id) REFERENCES competitors(id)
);

CREATE TABLE IF NOT EXISTS crawl_runs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    competitor_id TEXT NOT NULL,
    started_at TEXT NOT NULL,
    completed_at TEXT,
    status TEXT DEFAULT 'running',
    items_extracted INTEGER DEFAULT 0,
    tokens_used INTEGER DEFAULT 0,
    errors_json TEXT DEFAULT '[]'
);

CREATE INDEX IF NOT EXISTS idx_products_competitor ON products(competitor_id);
CREATE INDEX IF NOT EXISTS idx_news_competitor ON news_items(competitor_id);
CREATE INDEX IF NOT EXISTS idx_prices_competitor ON prices(competitor_id);
"""


class Database:
    def __init__(self, path: Path) -> None:
        self._path = path
        self._db: aiosqlite.Connection | None = None

    async def __aenter__(self) -> "Database":
        self._path.parent.mkdir(parents=True, exist_ok=True)
        self._db = await aiosqlite.connect(self._path)
        self._db.row_factory = aiosqlite.Row
        await self._db.executescript(SCHEMA)
        await self._db.commit()
        logger.info("db.connected", path=str(self._path))
        return self

    async def __aexit__(self, *args: object) -> None:
        if self._db:
            await self._db.close()

    async def upsert_competitor(self, competitor_id: str, name: str, base_url: str) -> None:
        await self._db.execute(
            "INSERT OR IGNORE INTO competitors(id, name, base_url) VALUES (?, ?, ?)",
            (competitor_id, name, base_url),
        )
        await self._db.commit()

    async def save_product(self, product: Product) -> None:
        await self._db.execute(
            """INSERT OR REPLACE INTO products
               (id, competitor_id, competitor_name, name, collection, series, format, thickness,
                finish, material, color, price_eur, certifications_json, technical_specs_json,
                image_urls_json, source_url, extracted_at)
               VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (
                product.id, product.competitor_id, product.competitor_name, product.name,
                product.collection, product.series, product.format, product.thickness,
                product.finish, product.material, product.color, product.price_eur,
                json.dumps(product.certifications), json.dumps(product.technical_specs),
                json.dumps(product.image_urls), product.source_url,
                product.extracted_at.isoformat(),
            ),
        )
        await self._db.commit()

    async def save_news(self, item: NewsItem) -> None:
        await self._db.execute(
            """INSERT OR REPLACE INTO news_items
               (id, competitor_id, competitor_name, title, summary, content,
                published_at, source_url, source_type, tags_json, extracted_at)
               VALUES (?,?,?,?,?,?,?,?,?,?,?)""",
            (
                item.id, item.competitor_id, item.competitor_name, item.title,
                item.summary, item.content,
                item.published_at.isoformat() if item.published_at else None,
                item.source_url, item.source_type,
                json.dumps(item.tags), item.extracted_at.isoformat(),
            ),
        )
        await self._db.commit()

    async def save_price(self, price: dict, competitor_id: str) -> None:
        now = datetime.utcnow().isoformat()
        await self._db.execute(
            """INSERT INTO prices
               (competitor_id, product_name, format, finish, price_eur, price_unit,
                price_type, valid_from, valid_until, source_url, extracted_at)
               VALUES (?,?,?,?,?,?,?,?,?,?,?)""",
            (
                competitor_id, price.get("product_name"), price.get("format"),
                price.get("finish"), price.get("price_eur"), price.get("price_unit"),
                price.get("price_type"), price.get("valid_from"), price.get("valid_until"),
                price.get("source_url"), now,
            ),
        )
        await self._db.commit()

    async def save_certification(self, cert: dict, competitor_id: str) -> None:
        now = datetime.utcnow().isoformat()
        await self._db.execute(
            """INSERT INTO certifications
               (competitor_id, product_name, collection, certifications_json,
                technical_specs_json, source_url, extracted_at)
               VALUES (?,?,?,?,?,?,?)""",
            (
                competitor_id, cert.get("product_name"), cert.get("collection"),
                json.dumps(cert.get("certifications", [])),
                json.dumps(cert.get("technical_specs", {})),
                cert.get("source_url"), now,
            ),
        )
        await self._db.commit()

    async def save_result(self, result: ExtractionResult) -> None:
        for product in result.products:
            await self.save_product(product)
        for item in result.news:
            await self.save_news(item)
        logger.info(
            "db.saved",
            competitor=result.metadata.competitor_id,
            products=len(result.products),
            news=len(result.news),
        )

    async def log_crawl_run(
        self,
        competitor_id: str,
        started_at: datetime,
        completed_at: datetime | None,
        status: str,
        items_extracted: int,
        tokens_used: int,
        errors: list[str],
    ) -> None:
        await self._db.execute(
            """INSERT INTO crawl_runs
               (competitor_id, started_at, completed_at, status, items_extracted, tokens_used, errors_json)
               VALUES (?,?,?,?,?,?,?)""",
            (
                competitor_id, started_at.isoformat(),
                completed_at.isoformat() if completed_at else None,
                status, items_extracted, tokens_used, json.dumps(errors),
            ),
        )
        await self._db.execute(
            "UPDATE competitors SET last_crawled_at=? WHERE id=?",
            (datetime.utcnow().isoformat(), competitor_id),
        )
        await self._db.commit()

    async def fetch_all(self, table: str, competitor_id: str | None = None) -> list[dict]:
        query = f"SELECT * FROM {table}"  # noqa: S608
        params: tuple = ()
        if competitor_id:
            query += " WHERE competitor_id=?"
            params = (competitor_id,)
        async with self._db.execute(query, params) as cursor:
            rows = await cursor.fetchall()
            return [dict(row) for row in rows]
