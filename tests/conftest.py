import os
import sys
from pathlib import Path

import pytest

# Ensure project root is in path
sys.path.insert(0, str(Path(__file__).parent.parent))

# Provide a dummy API key for tests so Settings doesn't fail on import
os.environ.setdefault("ANTHROPIC_API_KEY", "sk-ant-test-dummy-key")


@pytest.fixture
def competitor_config():
    from ceramics_crawler.models.competitor import CompetitorConfig, CompetitorTargets
    return CompetitorConfig(
        id="test_company",
        name="Test Company",
        base_url="https://www.test-ceramics.com",
        agent_class="WebCrawlerAgent",
        schedule="0 6 * * *",
        enabled=True,
        targets=CompetitorTargets(
            product_urls=["/en/collections"],
            rss_feeds=["https://www.test-ceramics.com/rss"],
            catalog_page="/en/downloads",
        ),
    )


@pytest.fixture
def sample_html():
    return """
    <html>
    <head><title>Test Ceramics</title></head>
    <body>
        <nav>Navigation here</nav>
        <main>
            <h1>Marble Collection</h1>
            <p>Premium porcelain stoneware tiles in 60x60 and 120x60 formats.</p>
            <p>Finish: Matt and Lappato. Certification: ISO 13006, CE marking.</p>
            <a href="/en/collections/marble">View collection</a>
            <a href="/downloads/catalogue.pdf">Download Catalogue (PDF)</a>
        </main>
        <footer>Footer content</footer>
        <script>console.log('test');</script>
    </body>
    </html>
    """


@pytest.fixture
def sample_rss():
    return """<?xml version="1.0" encoding="UTF-8"?>
    <rss version="2.0">
    <channel>
        <title>Test Ceramics News</title>
        <link>https://www.test-ceramics.com/news</link>
        <item>
            <title>New Marble Collection Launched at Cersaie 2025</title>
            <link>https://www.test-ceramics.com/news/marble-launch</link>
            <description>We are proud to present our new Marble collection.</description>
            <pubDate>Wed, 25 Sep 2025 09:00:00 GMT</pubDate>
        </item>
    </channel>
    </rss>
    """
