from __future__ import annotations

from tests.helpers import book

from agent.analyzer import analyze


def _cluster(prices: list[float], category: str = "Travel") -> list:
    return [
        book(title=f"Book {idx}", price=price, url=f"https://example.test/{idx}", category=category)
        for idx, price in enumerate(prices, start=1)
    ]


def test_analyzer_averages_and_planted_outlier():
    books = _cluster([10, 11, 12, 13, 14, 15, 16, 12])
    books.append(
        book(
            title="Rare First Edition Atlas",
            price=500.0,
            rating=5,
            stock_count=1,
            url="https://example.test/atlas",
            category="Poetry",
        )
    )
    analysis = analyze(books)
    assert analysis.count == 9
    assert analysis.mean_price is not None
    assert analysis.mean_price > 60
    assert analysis.median_price == 13.0
    kinds = {(item.title, item.kind) for item in analysis.anomalies}
    assert ("Rare First Edition Atlas", "PRICE_IQR") in kinds
    assert ("Rare First Edition Atlas", "PRICE_ZSCORE") in kinds
    assert ("Rare First Edition Atlas", "HIGH_PRICE_LOW_STOCK") in kinds
    poetry = next(item for item in analysis.category_trends if item.category == "Poetry")
    assert poetry.count == 1
    assert poetry.mean_price == 500.0


def test_analyzer_skips_zscore_when_n_below_eight():
    books = _cluster([10, 12, 11, 500])
    analysis = analyze(books)
    assert analysis.count == 4
    assert analysis.anomaly_note is not None
    assert "z-score" in analysis.anomaly_note
    kinds = {item.kind for item in analysis.anomalies}
    assert "PRICE_IQR" in kinds
    assert "PRICE_ZSCORE" not in kinds


def test_analyzer_empty_dataset():
    analysis = analyze([])
    assert analysis.count == 0
    assert analysis.anomalies == []
    assert analysis.anomaly_note == "No records to analyze."
