from pydantic import BaseModel, Field


class CompetitorTargets(BaseModel):
    product_urls: list[str] = Field(default_factory=list)
    rss_feeds: list[str] = Field(default_factory=list)
    catalog_page: str | None = None
    sitemap: str | None = "/sitemap.xml"


class CompetitorConfig(BaseModel):
    id: str
    name: str
    base_url: str
    agent_class: str
    schedule: str = "0 6 * * *"
    enabled: bool = True
    targets: CompetitorTargets = Field(default_factory=CompetitorTargets)

    @property
    def domain(self) -> str:
        from urllib.parse import urlparse
        return urlparse(self.base_url).netloc
