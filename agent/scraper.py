"""Category discovery and paginated listing scrape via HTTP / fixture tools."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
from urllib.parse import urlparse

from agent.models import ScrapeResult
from agent.tools.file_io import read_text, write_text
from agent.tools.html_parse import parse_categories, parse_listing
from agent.tools.http_fetch import FetchResult, fetch

FetchFn = Callable[[str], FetchResult]
FIXTURE_BASE = "https://fixture.local/"


def _safe_name(value: str) -> str:
    cleaned = "".join(ch if ch.isalnum() or ch in "-_" else "-" for ch in value)
    return cleaned.strip("-") or "page"


def _write_raw(raw_dir: Path | None, name: str, body: str) -> None:
    if raw_dir is None:
        return
    write_text(raw_dir / name, body)


def scrape_live(
    base_url: str,
    max_categories: int,
    max_pages: int,
    fetch_fn: FetchFn = fetch,
    raw_dir: Path | None = None,
) -> ScrapeResult:
    errors: list[str] = []
    home = fetch_fn(base_url)
    if home.error or not home.body:
        reason = home.error or "empty homepage"
        return ScrapeResult(errors=[f"{base_url}: {reason}"], source="live")

    _write_raw(raw_dir, "index.html", home.body)
    return _crawl_from_index(
        index_html=home.body,
        index_url=base_url,
        max_categories=max_categories,
        max_pages=max_pages,
        fetch_fn=fetch_fn,
        raw_dir=raw_dir,
        source="live",
        pages_fetched=1,
        errors=errors,
    )


def scrape_fixtures(
    fixtures_dir: Path,
    max_categories: int,
    max_pages: int,
    raw_dir: Path | None = None,
) -> ScrapeResult:
    index_path = Path(fixtures_dir) / "index.html"
    if not index_path.is_file():
        return ScrapeResult(
            errors=[f"missing fixture index: {index_path}"],
            source="fixtures",
        )
    html = read_text(index_path)
    _write_raw(raw_dir, "index.html", html)

    def fetch_fn(url: str) -> FetchResult:
        path = _fixture_path(Path(fixtures_dir), url)
        if not path.is_file():
            return FetchResult(url=url, status=404, body="", error=f"HTTP 404 ({path.name})")
        return FetchResult(url=url, status=200, body=read_text(path), error=None)

    return _crawl_from_index(
        index_html=html,
        index_url=FIXTURE_BASE,
        max_categories=max_categories,
        max_pages=max_pages,
        fetch_fn=fetch_fn,
        raw_dir=raw_dir,
        source="fixtures",
        pages_fetched=1,
        errors=[],
    )


def _fixture_path(fixtures_dir: Path, url: str) -> Path:
    parsed = urlparse(url)
    name = Path(parsed.path).name or "index.html"
    return fixtures_dir / name


def _crawl_from_index(
    *,
    index_html: str,
    index_url: str,
    max_categories: int,
    max_pages: int,
    fetch_fn: FetchFn,
    raw_dir: Path | None,
    source: str,
    pages_fetched: int,
    errors: list[str],
) -> ScrapeResult:
    categories = parse_categories(index_html, index_url)[: max(0, max_categories)]
    raw_books = []
    skipped = 0

    for category in categories:
        page_url = category.url
        for page_idx in range(max(0, max_pages)):
            result = fetch_fn(page_url)
            if result.error or not result.body:
                errors.append(f"{page_url}: {result.error or 'empty page'}")
                break
            pages_fetched += 1
            filename = f"{_safe_name(category.name)}-{page_idx + 1}.html"
            _write_raw(raw_dir, filename, result.body)
            books, next_url, page_skipped = parse_listing(result.body, category.name, page_url)
            raw_books.extend(books)
            skipped += page_skipped
            if not next_url:
                break
            page_url = next_url

    return ScrapeResult(
        books=raw_books,
        skipped_rows=skipped,
        pages_fetched=pages_fetched,
        categories_fetched=len(categories),
        errors=errors,
        source=source,
    )
