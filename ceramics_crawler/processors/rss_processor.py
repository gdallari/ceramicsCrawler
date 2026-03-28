from __future__ import annotations

import hashlib
from datetime import datetime, timezone

import feedparser
import structlog

from ceramics_crawler.models.news import NewsItem

logger = structlog.get_logger(__name__)


class RssProcessor:
    """Parses RSS/Atom feeds into NewsItem objects."""

    def parse(self, feed_url: str, raw_content: str, competitor_id: str, competitor_name: str) -> list[NewsItem]:
        feed = feedparser.parse(raw_content)
        items: list[NewsItem] = []
        for entry in feed.entries:
            try:
                item = self._entry_to_news(entry, feed_url, competitor_id, competitor_name)
                items.append(item)
            except Exception as exc:
                logger.warning("rss.parse_entry_error", url=feed_url, error=str(exc))
        logger.info("rss.parsed", url=feed_url, count=len(items))
        return items

    def _entry_to_news(
        self,
        entry: feedparser.util.FeedParserDict,
        feed_url: str,
        competitor_id: str,
        competitor_name: str,
    ) -> NewsItem:
        title = entry.get("title", "")
        link = entry.get("link", feed_url)
        summary = entry.get("summary", "")
        content_detail = entry.get("content", [{}])
        content = content_detail[0].get("value", summary) if content_detail else summary

        # Parse publication date
        published_at: datetime | None = None
        if hasattr(entry, "published_parsed") and entry.published_parsed:
            import time
            ts = time.mktime(entry.published_parsed)
            published_at = datetime.fromtimestamp(ts, tz=timezone.utc)

        # Stable ID from URL or title hash
        raw_id = link or f"{competitor_id}:{title}"
        item_id = f"{competitor_id}:{hashlib.md5(raw_id.encode()).hexdigest()[:10]}"

        tags = [t.get("term", "") for t in entry.get("tags", [])]

        return NewsItem(
            id=item_id,
            competitor_id=competitor_id,
            competitor_name=competitor_name,
            title=title,
            summary=summary or None,
            content=content or summary,
            published_at=published_at,
            source_url=link,
            source_type="rss",
            tags=[t for t in tags if t],
        )
