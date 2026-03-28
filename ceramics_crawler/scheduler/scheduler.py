from __future__ import annotations

import asyncio
from pathlib import Path

import structlog
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger

from ceramics_crawler.agents.orchestrator import OrchestratorAgent, load_competitor_configs
from ceramics_crawler.storage.database import Database
from ceramics_crawler.storage.json_store import JsonStore

logger = structlog.get_logger(__name__)


class CeramicsScheduler:
    """
    Wraps APScheduler to run each competitor agent on its configured cron schedule.
    Also supports running all agents immediately.
    """

    def __init__(
        self,
        config_path: Path,
        database_path: Path,
        output_path: Path,
        max_concurrent: int = 3,
    ) -> None:
        self._config_path = config_path
        self._database_path = database_path
        self._output_path = output_path
        self._max_concurrent = max_concurrent
        self._scheduler = AsyncIOScheduler()

    def _schedule_jobs(self) -> None:
        configs = load_competitor_configs(self._config_path)
        for config in configs:
            if not config.enabled:
                continue
            trigger = CronTrigger.from_crontab(config.schedule)
            self._scheduler.add_job(
                self._run_competitor,
                trigger=trigger,
                args=[config.id],
                id=f"crawl_{config.id}",
                name=f"Crawl {config.name}",
                replace_existing=True,
            )
            logger.info(
                "scheduler.job_added",
                competitor=config.id,
                schedule=config.schedule,
            )

    async def _run_competitor(self, competitor_id: str) -> None:
        logger.info("scheduler.trigger", competitor=competitor_id)
        async with Database(self._database_path) as db:
            json_store = JsonStore(self._output_path)
            orchestrator = OrchestratorAgent(
                config_path=self._config_path,
                db=db,
                json_store=json_store,
                max_concurrent=self._max_concurrent,
                competitor_filter=[competitor_id],
            )
            await orchestrator.run_all()

    async def run_now(self, competitor_filter: list[str] | None = None) -> None:
        """Run all (or filtered) competitors immediately, outside the scheduler."""
        async with Database(self._database_path) as db:
            json_store = JsonStore(self._output_path)
            orchestrator = OrchestratorAgent(
                config_path=self._config_path,
                db=db,
                json_store=json_store,
                max_concurrent=self._max_concurrent,
                competitor_filter=competitor_filter,
            )
            await orchestrator.run_all()

    def start(self) -> None:
        self._schedule_jobs()
        self._scheduler.start()
        logger.info("scheduler.started", jobs=len(self._scheduler.get_jobs()))

    def stop(self) -> None:
        self._scheduler.shutdown(wait=False)
        logger.info("scheduler.stopped")
