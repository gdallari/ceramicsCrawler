from __future__ import annotations

import asyncio
from datetime import datetime
from pathlib import Path

import structlog
import yaml

from ceramics_crawler.agents.competitors import AGENT_REGISTRY
from ceramics_crawler.models.competitor import CompetitorConfig, CompetitorTargets
from ceramics_crawler.models.extraction import ExtractionResult
from ceramics_crawler.storage.database import Database
from ceramics_crawler.storage.json_store import JsonStore

logger = structlog.get_logger(__name__)


def load_competitor_configs(yaml_path: Path) -> list[CompetitorConfig]:
    with open(yaml_path, encoding="utf-8") as f:
        data = yaml.safe_load(f)
    configs = []
    for item in data.get("competitors", []):
        targets_data = item.pop("targets", {})
        targets = CompetitorTargets(**targets_data)
        config = CompetitorConfig(**item, targets=targets)
        configs.append(config)
    return configs


class OrchestratorAgent:
    """
    Top-level coordinator that loads competitor configs, spawns specialized agents,
    runs them concurrently, and persists results to storage.
    """

    def __init__(
        self,
        config_path: Path,
        db: Database,
        json_store: JsonStore,
        max_concurrent: int = 3,
        competitor_filter: list[str] | None = None,
        extraction_types: list[str] | None = None,
    ) -> None:
        self._configs = load_competitor_configs(config_path)
        self._db = db
        self._json_store = json_store
        self._max_concurrent = max_concurrent
        self._competitor_filter = competitor_filter
        self._extraction_types = extraction_types
        self._semaphore = asyncio.Semaphore(max_concurrent)

    def _get_active_configs(self) -> list[CompetitorConfig]:
        configs = [c for c in self._configs if c.enabled]
        if self._competitor_filter:
            configs = [c for c in configs if c.id in self._competitor_filter]
        return configs

    def _build_agent(self, config: CompetitorConfig):
        agent_class = AGENT_REGISTRY.get(config.agent_class)
        if agent_class is None:
            raise ValueError(f"Unknown agent class: {config.agent_class}")
        return agent_class(config)

    async def _run_agent(self, config: CompetitorConfig) -> ExtractionResult | None:
        async with self._semaphore:
            agent = self._build_agent(config)
            started_at = datetime.utcnow()
            try:
                logger.info("orchestrator.agent_start", competitor=config.id)
                result = await agent.run()

                # Persist to DB and JSON
                await self._db.upsert_competitor(config.id, config.name, config.base_url)
                await self._db.save_result(result)

                # Save prices and certifications from raw_data
                for price in result.raw_data.get("prices", []):
                    await self._db.save_price(price, config.id)
                for cert in result.raw_data.get("certifications", []):
                    await self._db.save_certification(cert, config.id)

                self._json_store.save_result(result)

                await self._db.log_crawl_run(
                    competitor_id=config.id,
                    started_at=started_at,
                    completed_at=datetime.utcnow(),
                    status="success",
                    items_extracted=result.total_items,
                    tokens_used=result.metadata.tokens_used,
                    errors=result.metadata.errors,
                )
                logger.info(
                    "orchestrator.agent_done",
                    competitor=config.id,
                    items=result.total_items,
                    errors=len(result.metadata.errors),
                )
                return result

            except Exception as exc:
                logger.error("orchestrator.agent_error", competitor=config.id, error=str(exc))
                await self._db.log_crawl_run(
                    competitor_id=config.id,
                    started_at=started_at,
                    completed_at=datetime.utcnow(),
                    status="error",
                    items_extracted=0,
                    tokens_used=0,
                    errors=[str(exc)],
                )
                return None

    async def run_all(self) -> list[ExtractionResult]:
        configs = self._get_active_configs()
        if not configs:
            logger.warning("orchestrator.no_active_competitors")
            return []

        logger.info("orchestrator.start", competitors=[c.id for c in configs])
        tasks = [self._run_agent(config) for config in configs]
        results_raw = await asyncio.gather(*tasks, return_exceptions=False)
        results = [r for r in results_raw if r is not None]
        logger.info(
            "orchestrator.done",
            successful=len(results),
            failed=len(configs) - len(results),
            total_products=sum(len(r.products) for r in results),
            total_news=sum(len(r.news) for r in results),
        )
        return results
