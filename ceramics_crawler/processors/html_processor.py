from __future__ import annotations

import re
from urllib.parse import urljoin

from bs4 import BeautifulSoup


class HtmlProcessor:
    """Converts raw HTML to clean text and extracts structured links."""

    _NOISE_TAGS = {"script", "style", "noscript", "nav", "footer", "header", "iframe", "svg"}

    def clean(self, html: str) -> str:
        soup = BeautifulSoup(html, "lxml")
        for tag in soup(self._NOISE_TAGS):
            tag.decompose()
        text = soup.get_text(separator="\n", strip=True)
        # Collapse excessive blank lines
        text = re.sub(r"\n{3,}", "\n\n", text)
        return text.strip()

    def extract_links(self, html: str, base_url: str) -> list[str]:
        soup = BeautifulSoup(html, "lxml")
        links = []
        for a in soup.find_all("a", href=True):
            href = a["href"].strip()
            if href.startswith(("#", "javascript:", "mailto:", "tel:")):
                continue
            full = urljoin(base_url, href)
            links.append(full)
        return list(dict.fromkeys(links))  # deduplicate, preserve order

    def extract_pdf_links(self, html: str, base_url: str) -> list[str]:
        all_links = self.extract_links(html, base_url)
        return [l for l in all_links if l.lower().endswith(".pdf")]

    def extract_meta(self, html: str) -> dict[str, str]:
        soup = BeautifulSoup(html, "lxml")
        meta: dict[str, str] = {}
        for tag in soup.find_all("meta"):
            name = tag.get("name") or tag.get("property", "")
            content = tag.get("content", "")
            if name and content:
                meta[name] = content
        title_tag = soup.find("title")
        if title_tag:
            meta["title"] = title_tag.get_text(strip=True)
        return meta

    def extract_sitemap_urls(self, xml: str) -> list[str]:
        soup = BeautifulSoup(xml, "xml")
        return [loc.get_text(strip=True) for loc in soup.find_all("loc")]
