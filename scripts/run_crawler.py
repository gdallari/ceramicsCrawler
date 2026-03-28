"""
CLI entry point for the ceramics competitor crawler.

Usage examples:
  # Run all competitors immediately
  python -m scripts.run_crawler

  # Run only specific competitors
  python -m scripts.run_crawler --competitor marazzi --competitor florim

  # Start scheduler (daemon mode — runs indefinitely on cron schedules)
  python -m scripts.run_crawler --schedule

  # Run all competitors now AND keep scheduler running
  python -m scripts.run_crawler --schedule --run-now

  # Limit data types extracted
  python -m scripts.run_crawler --competitor marazzi --type products --type news
"""
from __future__ import annotations

import asyncio
import signal
import sys
from pathlib import Path
from typing import Annotated, Optional

import typer

# Ensure project root is in sys.path when run directly
sys.path.insert(0, str(Path(__file__).parent.parent))

from ceramics_crawler.utils.logging import setup_logging

app = typer.Typer(help="ceramicsCrawler — Ceramic competitor research agents")


@app.command()
def main(
    competitor: Annotated[
        Optional[list[str]],
        typer.Option("--competitor", "-c", help="Competitor ID(s) to run (default: all)"),
    ] = None,
    extraction_type: Annotated[
        Optional[list[str]],
        typer.Option(
            "--type", "-t",
            help="Data types to extract: products, news, prices, certifications (default: all)",
        ),
    ] = None,
    schedule: Annotated[
        bool,
        typer.Option("--schedule", "-s", help="Start scheduler daemon (cron mode)"),
    ] = False,
    run_now: Annotated[
        bool,
        typer.Option("--run-now", help="Run immediately before starting scheduler"),
    ] = False,
    config_path: Annotated[
        Path,
        typer.Option("--config", help="Path to competitors.yaml"),
    ] = Path("config/competitors.yaml"),
    log_level: Annotated[
        str,
        typer.Option("--log-level", help="Log level: DEBUG, INFO, WARNING, ERROR"),
    ] = "INFO",
) -> None:
    setup_logging(log_level)

    from config.settings import settings
    settings.ensure_directories()

    if schedule:
        asyncio.run(_run_scheduled(config_path, competitor, run_now, settings))
    else:
        asyncio.run(_run_once(config_path, competitor, extraction_type, settings))


async def _run_once(config_path, competitor_filter, extraction_types, settings) -> None:
    from ceramics_crawler.agents.orchestrator import OrchestratorAgent
    from ceramics_crawler.storage.database import Database
    from ceramics_crawler.storage.json_store import JsonStore

    async with Database(settings.database_path) as db:
        json_store = JsonStore(settings.output_path)
        orchestrator = OrchestratorAgent(
            config_path=config_path,
            db=db,
            json_store=json_store,
            max_concurrent=settings.max_concurrent_agents,
            competitor_filter=competitor_filter or None,
            extraction_types=extraction_types or None,
        )
        results = await orchestrator.run_all()
        typer.echo(f"\nDone. Extracted data from {len(results)} competitor(s).")
        for r in results:
            typer.echo(
                f"  [{r.metadata.competitor_id}] "
                f"{len(r.products)} products, {len(r.news)} news items"
            )


async def _run_scheduled(config_path, competitor_filter, run_now, settings) -> None:
    from ceramics_crawler.scheduler.scheduler import CeramicsScheduler

    scheduler = CeramicsScheduler(
        config_path=config_path,
        database_path=settings.database_path,
        output_path=settings.output_path,
        max_concurrent=settings.max_concurrent_agents,
    )

    if run_now:
        typer.echo("Running all competitors now before starting scheduler...")
        await scheduler.run_now(competitor_filter=competitor_filter or None)

    scheduler.start()
    typer.echo("Scheduler started. Press Ctrl+C to stop.")

    loop = asyncio.get_running_loop()
    stop_event = asyncio.Event()

    def _handle_signal(*_):
        stop_event.set()

    loop.add_signal_handler(signal.SIGINT, _handle_signal)
    loop.add_signal_handler(signal.SIGTERM, _handle_signal)

    await stop_event.wait()
    scheduler.stop()
    typer.echo("Scheduler stopped.")


if __name__ == "__main__":
    app()
