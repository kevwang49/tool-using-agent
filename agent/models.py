from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


DEFAULT_BASE_URL = "https://books.toscrape.com/"


@dataclass(frozen=True)
class Category:
    name: str
    url: str


@dataclass(frozen=True)
class RawBook:
    title: str
    price_text: str
    rating_text: str
    availability_text: str
    url: str
    category: str


@dataclass(frozen=True)
class Book:
    title: str
    price: float
    currency: str
    rating: int
    in_stock: bool
    stock_count: int | None
    url: str
    category: str


@dataclass
class ScrapeResult:
    books: list[RawBook] = field(default_factory=list)
    skipped_rows: int = 0
    pages_fetched: int = 0
    categories_fetched: int = 0
    errors: list[str] = field(default_factory=list)
    source: str = "live"


@dataclass
class CleanResult:
    books: list[Book] = field(default_factory=list)
    skipped_rows: int = 0


@dataclass(frozen=True)
class CategoryTrend:
    category: str
    count: int
    mean_price: float
    mean_rating: float
    in_stock_rate: float


@dataclass(frozen=True)
class Anomaly:
    title: str
    category: str
    price: float
    rating: int
    stock_count: int | None
    url: str
    kind: str
    explanation: str
    evidence: dict[str, Any] = field(default_factory=dict)


@dataclass
class Analysis:
    count: int = 0
    mean_price: float | None = None
    median_price: float | None = None
    stdev_price: float | None = None
    mean_rating: float | None = None
    in_stock_rate: float | None = None
    category_trends: list[CategoryTrend] = field(default_factory=list)
    anomalies: list[Anomaly] = field(default_factory=list)
    anomaly_note: str | None = None


@dataclass
class RunContext:
    source: str
    base_url: str
    pages_fetched: int
    categories_fetched: int
    skipped_rows: int
    fetch_errors: list[str] = field(default_factory=list)
    fallback_reason: str | None = None
    fixtures_dir: str | None = None


@dataclass
class PipelineConfig:
    source: str = "auto"
    base_url: str = DEFAULT_BASE_URL
    max_categories: int = 3
    max_pages: int = 1
    fixtures_dir: Path = field(default_factory=lambda: Path("fixtures"))
    raw_dir: Path | None = None


@dataclass
class PipelineResult:
    books: list[Book]
    analysis: Analysis
    context: RunContext
    report: dict[str, Any]
