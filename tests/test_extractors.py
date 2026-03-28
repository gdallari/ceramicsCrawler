"""Tests for extraction layer — mocks Claude API calls."""
from __future__ import annotations

import json
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from ceramics_crawler.extraction.extractors import Extractors, _make_id, _parse_json


def test_make_id():
    id1 = _make_id("marazzi", "Marble Bianco60x60")
    assert id1.startswith("marazzi:")
    assert len(id1) > len("marazzi:")


def test_parse_json_clean():
    raw = '{"products": []}'
    result = _parse_json(raw)
    assert result == {"products": []}


def test_parse_json_with_markdown_fences():
    raw = '```json\n{"products": []}\n```'
    result = _parse_json(raw)
    assert result == {"products": []}


@pytest.mark.asyncio
async def test_extract_products_empty_response():
    mock_client = AsyncMock()
    mock_client.extract = AsyncMock(return_value='{"products": []}')

    extractor = Extractors(client=mock_client)
    products = await extractor.extract_products(
        text="Some text",
        competitor_id="marazzi",
        competitor_name="Marazzi",
        source_url="https://marazzi.com/en/collections",
    )
    assert products == []
    mock_client.extract.assert_called_once()


@pytest.mark.asyncio
async def test_extract_products_with_data():
    mock_response = json.dumps({
        "products": [
            {
                "name": "Marmorea Bianco",
                "collection": "Marmorea",
                "format": "60x60 cm",
                "thickness": "10 mm",
                "finish": "matt",
                "material": "porcelain stoneware",
                "color": "white",
                "price_eur": None,
                "certifications": ["ISO 13006", "CE"],
                "technical_specs": {"water_absorption_pct": 0.05},
                "image_urls": [],
                "source_url": "https://marazzi.com/product/1",
            }
        ]
    })
    mock_client = AsyncMock()
    mock_client.extract = AsyncMock(return_value=mock_response)

    extractor = Extractors(client=mock_client)
    products = await extractor.extract_products(
        text="Page content",
        competitor_id="marazzi",
        competitor_name="Marazzi",
        source_url="https://marazzi.com/en/collections",
    )
    assert len(products) == 1
    assert products[0].name == "Marmorea Bianco"
    assert products[0].competitor_id == "marazzi"
    assert "ISO 13006" in products[0].certifications


@pytest.mark.asyncio
async def test_extract_news_with_data():
    mock_response = json.dumps({
        "news": [
            {
                "title": "New Collection at Cersaie",
                "summary": "Marazzi launches new collection.",
                "content": "Full press release text here.",
                "published_at": "2025-09-25T09:00:00Z",
                "tags": ["Cersaie", "new collection"],
                "source_url": "https://marazzi.com/news/1",
            }
        ]
    })
    mock_client = AsyncMock()
    mock_client.extract = AsyncMock(return_value=mock_response)

    extractor = Extractors(client=mock_client)
    news = await extractor.extract_news(
        text="News content",
        competitor_id="marazzi",
        competitor_name="Marazzi",
        source_url="https://marazzi.com/news",
    )
    assert len(news) == 1
    assert news[0].title == "New Collection at Cersaie"
    assert news[0].published_at is not None
    assert "Cersaie" in news[0].tags
