"""
CLI for exporting data from SQLite to CSV and/or JSON.

Usage examples:
  # Export all tables for all competitors to CSV
  python -m scripts.export_data

  # Export only products for marazzi
  python -m scripts.export_data --competitor marazzi --table products

  # Export to custom directory
  python -m scripts.export_data --output ./exports/2026-03/

  # Export as JSON (dumps all rows per table)
  python -m scripts.export_data --format json
"""
from __future__ import annotations

import asyncio
import json
import sys
from pathlib import Path
from typing import Annotated, Optional

import typer

sys.path.insert(0, str(Path(__file__).parent.parent))

app = typer.Typer(help="Export ceramicsCrawler data to CSV or JSON")

VALID_TABLES = ["products", "news_items", "prices", "certifications", "crawl_runs"]


@app.command()
def main(
    competitor: Annotated[
        Optional[str],
        typer.Option("--competitor", "-c", help="Filter by competitor ID"),
    ] = None,
    table: Annotated[
        Optional[list[str]],
        typer.Option(
            "--table", "-t",
            help=f"Table(s) to export: {', '.join(VALID_TABLES)} (default: all)",
        ),
    ] = None,
    output: Annotated[
        Path,
        typer.Option("--output", "-o", help="Output directory"),
    ] = Path("./exports"),
    fmt: Annotated[
        str,
        typer.Option("--format", "-f", help="Output format: csv or json"),
    ] = "csv",
    db_path: Annotated[
        Path,
        typer.Option("--db", help="Path to SQLite database"),
    ] = Path("./data/ceramics.db"),
    log_level: Annotated[
        str,
        typer.Option("--log-level", help="Log level"),
    ] = "INFO",
) -> None:
    from ceramics_crawler.utils.logging import setup_logging
    setup_logging(log_level)

    tables_to_export = [t for t in (table or VALID_TABLES) if t in VALID_TABLES]
    asyncio.run(_export(db_path, output, tables_to_export, competitor, fmt))


async def _export(db_path: Path, output: Path, tables: list[str], competitor: str | None, fmt: str) -> None:
    from ceramics_crawler.storage.database import Database
    from ceramics_crawler.storage.csv_exporter import CsvExporter

    output.mkdir(parents=True, exist_ok=True)

    async with Database(db_path) as db:
        if fmt == "csv":
            exporter = CsvExporter(db=db, export_path=output)
            export_map = {
                "products": exporter.export_products,
                "news_items": exporter.export_news,
                "prices": exporter.export_prices,
                "certifications": exporter.export_certifications,
            }
            for table_name in tables:
                if table_name in export_map:
                    path = await export_map[table_name](competitor)
                    typer.echo(f"Exported {table_name} → {path}")

        elif fmt == "json":
            for table_name in tables:
                rows = await db.fetch_all(table_name, competitor)
                suffix = f"_{competitor}" if competitor else "_all"
                filepath = output / f"{table_name}{suffix}.json"
                with open(filepath, "w", encoding="utf-8") as f:
                    json.dump(rows, f, ensure_ascii=False, indent=2, default=str)
                typer.echo(f"Exported {table_name} → {filepath} ({len(rows)} rows)")
        else:
            typer.echo(f"Unknown format: {fmt}. Use 'csv' or 'json'.", err=True)
            raise typer.Exit(1)


if __name__ == "__main__":
    app()
