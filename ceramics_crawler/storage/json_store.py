from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

import structlog

from ceramics_crawler.models.extraction import ExtractionResult

logger = structlog.get_logger(__name__)


class JsonStore:
    def __init__(self, output_path: Path) -> None:
        self._output_path = output_path
        self._output_path.mkdir(parents=True, exist_ok=True)

    def save_result(self, result: ExtractionResult) -> Path:
        ts = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
        competitor_id = result.metadata.competitor_id
        filename = f"{competitor_id}_{ts}.json"
        filepath = self._output_path / filename

        data = {
            "metadata": result.metadata.model_dump(mode="json"),
            "products": [p.model_dump(mode="json") for p in result.products],
            "collections": [c.model_dump(mode="json") for c in result.collections],
            "news": [n.model_dump(mode="json") for n in result.news],
        }

        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2, default=str)

        logger.info("json_store.saved", path=str(filepath), items=result.total_items)
        return filepath

    def save_all(self, results: list[ExtractionResult]) -> list[Path]:
        return [self.save_result(r) for r in results]
