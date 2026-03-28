"""Tests for Pydantic data models."""
from datetime import datetime

import pytest

from ceramics_crawler.models.competitor import CompetitorConfig, CompetitorTargets
from ceramics_crawler.models.extraction import ExtractionMetadata, ExtractionResult
from ceramics_crawler.models.news import NewsItem
from ceramics_crawler.models.product import Product, ProductCollection


def test_competitor_config_domain(competitor_config):
    assert competitor_config.domain == "www.test-ceramics.com"


def test_competitor_targets_defaults():
    targets = CompetitorTargets()
    assert targets.product_urls == []
    assert targets.rss_feeds == []
    assert targets.catalog_page is None


def test_product_model():
    p = Product(
        id="test_company:abc123",
        competitor_id="test_company",
        competitor_name="Test Company",
        name="Marble Bianco 60x60",
        collection="Marble",
        format="60x60 cm",
        finish="matt",
        material="porcelain stoneware",
        certifications=["ISO 13006", "CE"],
        technical_specs={"water_absorption_pct": 0.05},
        source_url="https://test.com/product",
    )
    assert p.id == "test_company:abc123"
    assert "ISO 13006" in p.certifications
    assert p.price_eur is None


def test_news_item_model():
    item = NewsItem(
        id="test:news001",
        competitor_id="test_company",
        competitor_name="Test Company",
        title="New Collection Launch",
        content="We launched a new collection.",
        source_url="https://test.com/news/1",
        source_type="rss",
    )
    assert item.source_type == "rss"
    assert item.published_at is None


def test_extraction_result_merge():
    now = datetime.utcnow()
    meta1 = ExtractionMetadata(
        competitor_id="test",
        source_url="https://test.com",
        source_type="web",
        started_at=now,
        pages_crawled=2,
        tokens_used=1000,
    )
    meta2 = ExtractionMetadata(
        competitor_id="test",
        source_url="https://test.com/pdf",
        source_type="pdf",
        started_at=now,
        pages_crawled=1,
        pdfs_processed=3,
        tokens_used=500,
    )
    r1 = ExtractionResult(metadata=meta1)
    r2 = ExtractionResult(metadata=meta2)

    merged = ExtractionResult.merge([r1, r2])
    assert merged.metadata.pages_crawled == 3
    assert merged.metadata.pdfs_processed == 3
    assert merged.metadata.tokens_used == 1500


def test_extraction_result_total_items():
    now = datetime.utcnow()
    meta = ExtractionMetadata(
        competitor_id="test", source_url="https://test.com",
        source_type="web", started_at=now,
    )
    result = ExtractionResult(metadata=meta)
    assert result.total_items == 0
