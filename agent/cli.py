"""CLI: scrape, analyze, and write a Markdown catalog report."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from agent.models import PipelineConfig
from agent.orchestrator import run_pipeline
from agent.paths import default_fixtures_dir
from agent.tools.file_io import write_text


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Scrape a public book catalog, analyze it, and write a Markdown report.",
    )
    parser.add_argument(
        "--source",
        choices=("auto", "live", "fixtures"),
        default="auto",
        help="Data source (default: auto — probe live, fall back to fixtures)",
    )
    parser.add_argument(
        "--base-url",
        default="https://books.toscrape.com/",
        help="Live catalog homepage",
    )
    parser.add_argument(
        "--fixtures-dir",
        type=Path,
        default=default_fixtures_dir(),
        help="Directory of offline HTML fixtures",
    )
    parser.add_argument(
        "--max-categories",
        type=int,
        default=3,
        help="Maximum category listing pages to crawl (default: 3)",
    )
    parser.add_argument(
        "--max-pages",
        type=int,
        default=1,
        help="Maximum listing pages per category (default: 1)",
    )
    parser.add_argument(
        "--out",
        type=Path,
        default=Path("output/report.md"),
        help="Path to write the Markdown report",
    )
    parser.add_argument(
        "--raw-dir",
        type=Path,
        default=None,
        help="Optional directory for fetched HTML and cleaned JSON",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    config = PipelineConfig(
        source=args.source,
        base_url=args.base_url,
        max_categories=args.max_categories,
        max_pages=args.max_pages,
        fixtures_dir=args.fixtures_dir,
        raw_dir=args.raw_dir,
    )
    result = run_pipeline(config)
    write_text(args.out, result.report["markdown"])

    summary = result.report["summary"]
    context = result.context
    print(f"Source: {context.source}")
    print(
        f"Loaded {summary['count']} books ({context.skipped_rows} skipped) "
        f"from {context.pages_fetched} pages / {context.categories_fetched} categories"
    )
    if summary["count"]:
        print(
            f"Mean price GBP {summary['mean_price']:.2f}  "
            f"median GBP {summary['median_price']:.2f}  "
            f"mean rating {summary['mean_rating']:.2f}"
        )
    print(f"Anomalies: {summary['anomaly_count']}")
    if context.fallback_reason:
        print(f"Fallback: {context.fallback_reason}")
    print(f"Wrote {args.out}")

    if args.source == "live" and summary["count"] == 0:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
