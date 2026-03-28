"""Tests for content processors."""
import pytest

from ceramics_crawler.processors.html_processor import HtmlProcessor
from ceramics_crawler.processors.rss_processor import RssProcessor
from ceramics_crawler.processors.text_chunker import TextChunker


def test_html_processor_clean(sample_html):
    processor = HtmlProcessor()
    text = processor.clean(sample_html)
    assert "Marble Collection" in text
    assert "porcelain stoneware" in text
    # Noise tags removed
    assert "console.log" not in text
    assert "Navigation here" not in text


def test_html_processor_extract_links(sample_html):
    processor = HtmlProcessor()
    links = processor.extract_links(sample_html, "https://www.test-ceramics.com")
    assert any("collections/marble" in l for l in links)
    assert any("catalogue.pdf" in l for l in links)


def test_html_processor_extract_pdf_links(sample_html):
    processor = HtmlProcessor()
    pdf_links = processor.extract_pdf_links(sample_html, "https://www.test-ceramics.com")
    assert len(pdf_links) == 1
    assert pdf_links[0].endswith(".pdf")


def test_html_processor_sitemap_urls():
    processor = HtmlProcessor()
    xml = """<?xml version="1.0"?>
    <urlset><url><loc>https://test.com/page1</loc></url>
    <url><loc>https://test.com/page2</loc></url></urlset>"""
    urls = processor.extract_sitemap_urls(xml)
    assert "https://test.com/page1" in urls
    assert "https://test.com/page2" in urls


def test_rss_processor_parse(sample_rss):
    processor = RssProcessor()
    items = processor.parse(
        "https://test.com/rss", sample_rss, "test_company", "Test Company"
    )
    assert len(items) == 1
    assert "Marble" in items[0].title
    assert items[0].source_type == "rss"
    assert items[0].competitor_id == "test_company"


def test_text_chunker_no_split():
    chunker = TextChunker(max_chars=1000)
    text = "Short text"
    chunks = chunker.chunk(text)
    assert len(chunks) == 1
    assert chunks[0] == text


def test_text_chunker_splits_long_text():
    chunker = TextChunker(max_chars=100, overlap_chars=10)
    text = "A" * 250
    chunks = chunker.chunk(text)
    assert len(chunks) > 1
    for chunk in chunks:
        assert len(chunk) <= 100


def test_text_chunker_empty():
    chunker = TextChunker()
    chunks = chunker.chunk("")
    assert chunks == []
