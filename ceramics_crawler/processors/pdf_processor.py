from __future__ import annotations

import io

import pdfplumber
import structlog

logger = structlog.get_logger(__name__)


class PdfProcessor:
    """Extracts text from PDF bytes using pdfplumber."""

    def __init__(self, max_pages: int = 100) -> None:
        self._max_pages = max_pages

    def extract_text(self, pdf_bytes: bytes) -> str:
        pages_text: list[str] = []
        try:
            with pdfplumber.open(io.BytesIO(pdf_bytes)) as pdf:
                total = len(pdf.pages)
                limit = min(total, self._max_pages)
                if total > self._max_pages:
                    logger.warning(
                        "pdf.pages_truncated",
                        total=total,
                        limit=self._max_pages,
                    )
                for page in pdf.pages[:limit]:
                    text = page.extract_text() or ""
                    if text.strip():
                        pages_text.append(text)
        except Exception as exc:
            logger.error("pdf.extract_error", error=str(exc))
            return ""
        return "\n\n".join(pages_text)

    def extract_tables(self, pdf_bytes: bytes) -> list[list[list[str | None]]]:
        tables: list[list[list[str | None]]] = []
        try:
            with pdfplumber.open(io.BytesIO(pdf_bytes)) as pdf:
                for page in pdf.pages[: self._max_pages]:
                    page_tables = page.extract_tables()
                    if page_tables:
                        tables.extend(page_tables)
        except Exception as exc:
            logger.error("pdf.table_extract_error", error=str(exc))
        return tables
