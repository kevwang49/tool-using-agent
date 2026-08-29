from __future__ import annotations

from datetime import datetime, timezone

from agent.analyzer import analyze
from agent.cleaner import clean_books
from agent.models import RunContext
from agent.report_generator import build_report
from agent.scraper import scrape_fixtures


REQUIRED_HEADINGS = [
    "# Book Catalog Analysis Report",
    "## Run metadata",
    "## Executive summary",
    "## Overall statistics",
    "## Category trends",
    "## Anomalies",
    "## Methodology",
]


def test_report_contains_required_sections(fixtures_dir):
    scrape = scrape_fixtures(fixtures_dir, max_categories=3, max_pages=1)
    cleaned = clean_books(scrape.books)
    analysis = analyze(cleaned.books)
    context = RunContext(
        source="fixtures",
        base_url=str(fixtures_dir),
        pages_fetched=scrape.pages_fetched,
        categories_fetched=scrape.categories_fetched,
        skipped_rows=scrape.skipped_rows + cleaned.skipped_rows,
        fixtures_dir=str(fixtures_dir),
    )
    report = build_report(
        cleaned.books,
        analysis,
        context,
        generated_at=datetime(2026, 8, 28, 12, 0, tzinfo=timezone.utc),
    )
    markdown = report["markdown"]
    for heading in REQUIRED_HEADINGS:
        assert heading in markdown
    assert report["summary"]["count"] == 19
    assert report["input"]["skipped_rows"] == 1
    assert "Rare First Edition Atlas" in markdown
    assert "£499.99" in markdown
    assert report["generated_at"] == "2026-08-28T12:00:00Z"


def test_empty_report_still_has_structure():
    context = RunContext(
        source="live",
        base_url="https://books.toscrape.com/",
        pages_fetched=0,
        categories_fetched=0,
        skipped_rows=0,
        fetch_errors=["https://books.toscrape.com/: connection timed out"],
    )
    report = build_report([], analyze([]), context)
    assert "## Overall statistics" in report["markdown"]
    assert "No records" in report["markdown"]
    assert report["summary"]["count"] == 0
