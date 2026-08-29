"""Statistical analysis over the cleaned catalog (stdlib only)."""

from __future__ import annotations

import statistics
from collections import defaultdict

from agent.models import Analysis, Anomaly, Book, CategoryTrend

ZSCORE_THRESHOLD = 2.5
IQR_MULTIPLIER = 1.5
LOW_STOCK_MAX = 2
MIN_ZSCORE_N = 8
MIN_IQR_N = 4


def analyze(books: list[Book]) -> Analysis:
    if not books:
        return Analysis(count=0, anomaly_note="No records to analyze.")

    prices = [book.price for book in books]
    ratings = [book.rating for book in books]
    n = len(books)
    mean_price = statistics.mean(prices)
    median_price = statistics.median(prices)
    stdev_price = statistics.pstdev(prices) if n >= 2 else 0.0
    mean_rating = statistics.mean(ratings)
    in_stock_rate = sum(1 for book in books if book.in_stock) / n

    trends = _category_trends(books)
    anomalies: list[Anomaly] = []
    note: str | None = None

    if n < MIN_IQR_N:
        note = f"Fewer than {MIN_IQR_N} records; price-outlier tests were skipped."
    else:
        anomalies.extend(_iqr_outliers(books, prices))
        if n < MIN_ZSCORE_N:
            extra = f"Fewer than {MIN_ZSCORE_N} records; z-score anomalies were skipped."
            note = extra if note is None else f"{note} {extra}"
        elif stdev_price > 0:
            anomalies.extend(_zscore_outliers(books, mean_price, stdev_price))

    anomalies.extend(_high_price_low_stock(books, median_price))
    anomalies = _dedupe(anomalies)
    return Analysis(
        count=n,
        mean_price=_r(mean_price),
        median_price=_r(median_price),
        stdev_price=_r(stdev_price),
        mean_rating=_r(mean_rating, 3),
        in_stock_rate=_r(in_stock_rate, 4),
        category_trends=trends,
        anomalies=anomalies,
        anomaly_note=note,
    )


def _category_trends(books: list[Book]) -> list[CategoryTrend]:
    grouped: dict[str, list[Book]] = defaultdict(list)
    for book in books:
        grouped[book.category].append(book)
    trends: list[CategoryTrend] = []
    for category, group in grouped.items():
        trends.append(
            CategoryTrend(
                category=category,
                count=len(group),
                mean_price=_r(statistics.mean(item.price for item in group)),
                mean_rating=_r(statistics.mean(item.rating for item in group), 3),
                in_stock_rate=_r(sum(1 for item in group if item.in_stock) / len(group), 4),
            )
        )
    trends.sort(key=lambda item: (-item.mean_price, item.category))
    return trends


def _iqr_outliers(books: list[Book], prices: list[float]) -> list[Anomaly]:
    q1, _q2, q3 = statistics.quantiles(prices, n=4, method="inclusive")
    iqr = q3 - q1
    if iqr <= 0:
        return []
    low = q1 - IQR_MULTIPLIER * iqr
    high = q3 + IQR_MULTIPLIER * iqr
    found: list[Anomaly] = []
    for book in books:
        if book.price < low or book.price > high:
            found.append(
                _anomaly(
                    book,
                    kind="PRICE_IQR",
                    explanation=(
                        f"{book.title} is priced at {book.currency} {book.price:.2f}, "
                        f"outside the IQR fence [{low:.2f}, {high:.2f}]."
                    ),
                    evidence={"q1": _r(q1), "q3": _r(q3), "iqr": _r(iqr), "low": _r(low), "high": _r(high)},
                )
            )
    return found


def _zscore_outliers(books: list[Book], mean_price: float, stdev_price: float) -> list[Anomaly]:
    found: list[Anomaly] = []
    for book in books:
        zscore = (book.price - mean_price) / stdev_price
        if abs(zscore) >= ZSCORE_THRESHOLD:
            found.append(
                _anomaly(
                    book,
                    kind="PRICE_ZSCORE",
                    explanation=(
                        f"{book.title} has a price z-score of {zscore:.2f} "
                        f"(threshold {ZSCORE_THRESHOLD})."
                    ),
                    evidence={
                        "zscore": _r(zscore, 3),
                        "mean_price": _r(mean_price),
                        "stdev_price": _r(stdev_price),
                        "threshold": ZSCORE_THRESHOLD,
                    },
                )
            )
    return found


def _high_price_low_stock(books: list[Book], median_price: float) -> list[Anomaly]:
    found: list[Anomaly] = []
    for book in books:
        if book.stock_count is None or book.stock_count > LOW_STOCK_MAX:
            continue
        if book.price < median_price:
            continue
        found.append(
            _anomaly(
                book,
                kind="HIGH_PRICE_LOW_STOCK",
                explanation=(
                    f"{book.title} is at or above the median price "
                    f"({book.currency} {median_price:.2f}) with only {book.stock_count} left in stock."
                ),
                evidence={"median_price": _r(median_price), "stock_count": book.stock_count},
            )
        )
    return found


def _anomaly(book: Book, *, kind: str, explanation: str, evidence: dict) -> Anomaly:
    return Anomaly(
        title=book.title,
        category=book.category,
        price=book.price,
        rating=book.rating,
        stock_count=book.stock_count,
        url=book.url,
        kind=kind,
        explanation=explanation,
        evidence=evidence,
    )


def _dedupe(anomalies: list[Anomaly]) -> list[Anomaly]:
    seen: set[tuple[str, str]] = set()
    unique: list[Anomaly] = []
    for item in anomalies:
        key = (item.url, item.kind)
        if key in seen:
            continue
        seen.add(key)
        unique.append(item)
    return unique


def _r(value: float, digits: int = 2) -> float:
    return round(float(value), digits)
