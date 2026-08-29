"""Multi-step scrape → clean → analyze → report workflow."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

from agent.analyzer import analyze
from agent.cleaner import clean_books
from agent.models import PipelineConfig, PipelineResult, RunContext, ScrapeResult
from agent.paths import default_fixtures_dir
from agent.report_generator import build_report
from agent.scraper import scrape_fixtures, scrape_live
from agent.tools.file_io import write_json
from agent.tools.http_fetch import FetchResult, fetch

FetchFn = Callable[[str], FetchResult]


def run_pipeline(config: PipelineConfig | None = None, fetch_fn: FetchFn | None = None) -> PipelineResult:
    cfg = config or PipelineConfig(fixtures_dir=default_fixtures_dir())
    getter = fetch_fn or fetch
    fixtures_dir = Path(cfg.fixtures_dir)

    source, fallback_reason, probe_error = _resolve_source(cfg.source, cfg.base_url, getter)
    scrape = _scrape(source, cfg, fixtures_dir, getter)

    if cfg.source == "auto" and source == "live" and scrape.pages_fetched <= 1 and not scrape.books:
        fallback_reason = fallback_reason or _first_error(scrape) or "live scrape produced no records"
        source = "fixtures"
        scrape = scrape_fixtures(
            fixtures_dir,
            cfg.max_categories,
            cfg.max_pages,
            raw_dir=cfg.raw_dir,
        )

    cleaned = clean_books(scrape.books)
    skipped = scrape.skipped_rows + cleaned.skipped_rows
    analysis = analyze(cleaned.books)
    errors = list(scrape.errors)
    if probe_error and probe_error not in errors and cfg.source == "auto" and source == "fixtures":
        errors.insert(0, probe_error)

    context = RunContext(
        source=source,
        base_url=cfg.base_url if source == "live" else str(fixtures_dir),
        pages_fetched=scrape.pages_fetched,
        categories_fetched=scrape.categories_fetched,
        skipped_rows=skipped,
        fetch_errors=errors,
        fallback_reason=fallback_reason,
        fixtures_dir=str(fixtures_dir) if source == "fixtures" else None,
    )
    report = build_report(cleaned.books, analysis, context)
    _maybe_dump(cfg.raw_dir, cleaned.books, analysis, context)
    return PipelineResult(books=cleaned.books, analysis=analysis, context=context, report=report)


def _resolve_source(requested: str, base_url: str, fetch_fn: FetchFn) -> tuple[str, str | None, str | None]:
    if requested == "fixtures":
        return "fixtures", None, None
    if requested == "live":
        return "live", None, None
    probe = fetch_fn(base_url)
    if probe.error or probe.status != 200 or not probe.body:
        reason = probe.error or f"HTTP {probe.status}"
        return "fixtures", f"live probe failed: {reason}", f"{base_url}: {reason}"
    return "live", None, None


def _scrape(source: str, cfg: PipelineConfig, fixtures_dir: Path, fetch_fn: FetchFn) -> ScrapeResult:
    if source == "fixtures":
        return scrape_fixtures(
            fixtures_dir,
            cfg.max_categories,
            cfg.max_pages,
            raw_dir=cfg.raw_dir,
        )
    return scrape_live(
        cfg.base_url,
        cfg.max_categories,
        cfg.max_pages,
        fetch_fn=fetch_fn,
        raw_dir=cfg.raw_dir,
    )


def _first_error(scrape: ScrapeResult) -> str | None:
    return scrape.errors[0] if scrape.errors else None


def _maybe_dump(raw_dir: Path | None, books, analysis, context: RunContext) -> None:
    if raw_dir is None:
        return
    write_json(
        Path(raw_dir) / "cleaned_books.json",
        [
            {
                "title": book.title,
                "price": book.price,
                "currency": book.currency,
                "rating": book.rating,
                "in_stock": book.in_stock,
                "stock_count": book.stock_count,
                "url": book.url,
                "category": book.category,
            }
            for book in books
        ],
    )
    write_json(
        Path(raw_dir) / "analysis.json",
        {
            "count": analysis.count,
            "mean_price": analysis.mean_price,
            "median_price": analysis.median_price,
            "anomaly_count": len(analysis.anomalies),
            "source": context.source,
        },
    )
