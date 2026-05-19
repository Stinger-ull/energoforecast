#!/usr/bin/env python3
"""Universal Web Scraper — CLI entry point.

Usage:
    python scraper.py --source books --output data/books.csv --format csv
    python scraper.py --source quotes --output data/quotes.json --format json
    python scraper.py --source books --output data/books.xlsx --format excel
"""

import argparse
import sys

from rich.console import Console
from rich.table import Table

from scrapers import SCRAPERS
from exporters.exporter import export_data

console = Console()


def main() -> None:
    parser = argparse.ArgumentParser(description="Universal Web Scraper")
    parser.add_argument(
        "--source",
        choices=list(SCRAPERS.keys()),
        required=True,
        help="Data source to scrape",
    )
    parser.add_argument(
        "--output",
        required=True,
        help="Output file path (e.g., data/books.csv)",
    )
    parser.add_argument(
        "--format",
        choices=["csv", "json", "excel"],
        default="csv",
        help="Output format (default: csv)",
    )
    parser.add_argument(
        "--pages",
        type=int,
        default=3,
        help="Maximum pages to scrape (default: 3)",
    )
    args = parser.parse_args()

    console.print(f"\n[bold green]Starting scraper:[/] {args.source}")
    console.print(f"[dim]Output: {args.output} ({args.format})[/dim]\n")

    scraper_cls = SCRAPERS[args.source]
    scraper = scraper_cls()

    console.print(f"[yellow]Scraping from {scraper.source_name()}...[/]")
    data = scraper.scrape(max_pages=args.pages)

    if not data:
        console.print("[red]No data scraped. Exiting.[/]")
        sys.exit(1)

    # Preview table
    table = Table(title=f"Preview — {len(data)} records")
    for key in data[0]:
        table.add_column(key, style="cyan", overflow="ellipsis", max_width=40)
    for row in data[:5]:
        table.add_row(*[str(v) for v in row.values()])
    console.print(table)

    # Export
    path = export_data(data, args.output, args.format)
    console.print(f"\n[bold green]Done![/] Saved {len(data)} records to [underline]{path}[/]\n")


if __name__ == "__main__":
    main()
