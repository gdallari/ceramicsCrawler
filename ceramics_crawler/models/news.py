from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class NewsItem(BaseModel):
    id: str = Field(description="Unique identifier (competitor_id:slug/hash)")
    competitor_id: str
    competitor_name: str
    title: str
    summary: str | None = None
    content: str
    published_at: datetime | None = None
    source_url: str
    source_type: Literal["rss", "web", "pdf"] = "web"
    tags: list[str] = Field(default_factory=list)
    extracted_at: datetime = Field(default_factory=datetime.utcnow)


class PressRelease(NewsItem):
    source_type: Literal["rss", "web", "pdf"] = "pdf"
    document_url: str | None = None
    event: str | None = Field(None, description="Trade fair or event name (e.g. 'Cersaie 2024')")
