from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import datetime

import structlog

from ceramics_crawler.models.competitor import CompetitorConfig
from ceramics_crawler.models.extraction import ExtractionMetadata, ExtractionResult


class BaseAgent(ABC):
    """Abstract base class for all crawler agents."""

    def __init__(self, config: CompetitorConfig) -> None:
        self.config = config
        self.logger = structlog.get_logger(self.__class__.__name__).bind(
            competitor=config.id
        )

    @abstractmethod
    async def run(self) -> ExtractionResult:
        """Execute the agent and return extracted results."""
        ...

    def _make_metadata(self, source_url: str, source_type: str) -> ExtractionMetadata:
        return ExtractionMetadata(
            competitor_id=self.config.id,
            source_url=source_url,
            source_type=source_type,  # type: ignore[arg-type]
            started_at=datetime.utcnow(),
        )

    def _empty_result(self, source_url: str, source_type: str = "web") -> ExtractionResult:
        return ExtractionResult(
            metadata=self._make_metadata(source_url, source_type),
        )
