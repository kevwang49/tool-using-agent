"""Build the Markdown report and the structured dict used by the UI."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from agent.models import Analysis, Anomaly, Book, CategoryTrend, RunContext


def build_report(
    books: list[Book],
    analysis: Analysis,
    context: RunContext,
    generated_at: datetime | None = None,
) -> dict[str, Any]:
    when = generated_at or datetime.now(timezone.utc)
    timestamp = when.isoformat().replace("+00:00", "Z")
    payload = {
        "generated_at": timestamp,
        "input": {
            "source": context.source,
            "base_url": context.base_url,
            "pages_fetched": context.pages_fetched,
            "categories_fetched": context.categories_fetched,
            "count": analysis.count,
            "skipped_rows": context.skipped_rows,
            "fallback_reason": context.fallback_reason,
            "fixtures_dir": context.fixtures_dir,
            "fetch_errors": list(context.fetch_errors),
        },
        "summary": {
            "count": analysis.count,
            "mean_price": analysis.mean_price,
            "median_price": analysis.median_price,
            "stdev_price": analysis.stdev_price,
            "mean_rating": analysis.mean_rating,
            "in_stock_rate": analysis.in_stock_rate,
            "anomaly_count": len(analysis.anomalies),
            "anomaly_note": analysis.anomaly_note,
        },
        "category_trends": [_trend_item(item) for item in analysis.category_trends],
        "anomalies": [_anomaly_item(item) for item in analysis.anomalies],
        "books": [_book_item(book) for book in books],
        "methodology": _methodology_text(),
    }
    payload["markdown"] = render_markdown(payload)
    return payload


def render_markdown(report: dict[str, Any]) -> str:
    inp = report["input"]
    summary = report["summary"]
    lines = [
        "# Book Catalog Analysis Report",
        "",
        "## Run metadata",
        "",
        f"- Generated at: {report['generated_at']}",
        f"- Source: `{inp['source']}`",
        f"- Base URL: {inp['base_url']}",
        f"- Pages fetched: {inp['pages_fetched']}",
        f"- Categories fetched: {inp['categories_fetched']}",
        f"- Records: {inp['count']}",
        f"- Skipped rows: {inp['skipped_rows']}",
    ]
    if inp.get("fallback_reason"):
        lines.append(f"- Fallback reason: {inp['fallback_reason']}")
    if inp.get("fetch_errors"):
        lines.append("- Fetch errors:")
        for error in inp["fetch_errors"]:
            lines.append(f"  - {error}")
    lines.extend(["", "## Executive summary", "", _executive_summary(report), ""])

    lines.extend(["## Overall statistics", ""])
    if summary["count"] == 0:
        lines.append("No records were available after cleaning.")
    else:
        lines.extend(
            [
                "| Metric | Value |",
                "|---|---|",
                f"| Books | {summary['count']} |",
                f"| Mean price | {_money(summary['mean_price'])} |",
                f"| Median price | {_money(summary['median_price'])} |",
                f"| Price stdev | {_money(summary['stdev_price'])} |",
                f"| Mean rating | {_num(summary['mean_rating'], 2)} / 5 |",
                f"| In-stock rate | {_pct(summary['in_stock_rate'])} |",
                f"| Anomalies | {summary['anomaly_count']} |",
            ]
        )
    lines.append("")

    lines.extend(["## Category trends", ""])
    trends = report["category_trends"]
    if not trends:
        lines.append("No category trends to report.")
    else:
        lines.extend(
            [
                "| Category | Books | Mean price | Mean rating | In stock |",
                "|---|---:|---:|---:|---:|",
            ]
        )
        for item in trends:
            lines.append(
                f"| {item['category']} | {item['count']} | {_money(item['mean_price'])} | "
                f"{_num(item['mean_rating'], 2)} | {_pct(item['in_stock_rate'])} |"
            )
    lines.append("")

    lines.extend(["## Anomalies", ""])
    if summary.get("anomaly_note"):
        lines.append(summary["anomaly_note"])
        lines.append("")
    anomalies = report["anomalies"]
    if not anomalies:
        lines.append("No anomalies were flagged.")
        lines.append("")
    else:
        for item in anomalies:
            stock = "unknown" if item["stock_count"] is None else str(item["stock_count"])
            lines.extend(
                [
                    f"### {item['title']} (`{item['kind']}`)",
                    "",
                    item["explanation"],
                    "",
                    f"- Category: {item['category']}",
                    f"- Price: {_money(item['price'])}",
                    f"- Rating: {item['rating']} / 5",
                    f"- Stock: {stock}",
                    f"- URL: {item['url']}",
                    "",
                ]
            )

    lines.extend(["## Methodology", "", report["methodology"].rstrip(), ""])
    return "\n".join(lines)


def _executive_summary(report: dict[str, Any]) -> str:
    summary = report["summary"]
    inp = report["input"]
    if summary["count"] == 0:
        return (
            f"The agent fetched {inp['pages_fetched']} page(s) from `{inp['source']}` "
            "but produced no usable records. The report below documents the run and any fetch errors."
        )
    skipped = inp["skipped_rows"]
    card_word = "card" if skipped == 1 else "cards"
    page_word = "page" if inp["pages_fetched"] == 1 else "pages"
    cat_word = "category" if inp["categories_fetched"] == 1 else "categories"
    lead = (
        f"Scraped {summary['count']} books across {inp['categories_fetched']} "
        f"{cat_word} from `{inp['source']}` ({inp['pages_fetched']} {page_word}, "
        f"{skipped} {card_word} skipped)."
    )
    stats = (
        f" Mean price is {_money(summary['mean_price'])} "
        f"(median {_money(summary['median_price'])}); "
        f"mean rating is {_num(summary['mean_rating'], 2)} / 5; "
        f"{_pct(summary['in_stock_rate'])} of titles are in stock."
    )
    anomalies = report["anomalies"]
    if anomalies:
        top = anomalies[0]
        tail = (
            f" {summary['anomaly_count']} anomal"
            f"{'y' if summary['anomaly_count'] == 1 else 'ies'} flagged, "
            f"starting with {top['title']} ({top['kind']})."
        )
    else:
        tail = " No price or stock anomalies were flagged."
    return lead + stats + tail


def _methodology_text() -> str:
    return (
        "Listing pages and the category sidebar were fetched with the HTTP tool "
        "(timeouts and retries on 429/5xx). Cards were parsed from `article.product_pod` "
        "without visiting product detail pages. Prices were normalized to a numeric amount "
        "and ISO currency; star-rating CSS classes mapped One–Five to 1–5; stock counts "
        "were taken from `In stock (N available)` when present. Duplicate product URLs "
        "were dropped. Category trends use the arithmetic mean. Price outliers use a 1.5× "
        "IQR fence when n ≥ 4 and a |z| ≥ 2.5 rule when n ≥ 8. High-price / low-stock "
        "flags titles at or above the median price with 2 or fewer units left. "
        "When the live host is unreachable, `auto` mode switches to checked-in HTML fixtures."
    )


def _trend_item(item: CategoryTrend) -> dict[str, Any]:
    return {
        "category": item.category,
        "count": item.count,
        "mean_price": item.mean_price,
        "mean_rating": item.mean_rating,
        "in_stock_rate": item.in_stock_rate,
    }


def _anomaly_item(item: Anomaly) -> dict[str, Any]:
    return {
        "title": item.title,
        "category": item.category,
        "price": item.price,
        "rating": item.rating,
        "stock_count": item.stock_count,
        "url": item.url,
        "kind": item.kind,
        "explanation": item.explanation,
        "evidence": item.evidence,
    }


def _book_item(book: Book) -> dict[str, Any]:
    return {
        "title": book.title,
        "price": book.price,
        "currency": book.currency,
        "rating": book.rating,
        "in_stock": book.in_stock,
        "stock_count": book.stock_count,
        "url": book.url,
        "category": book.category,
    }


def _money(value: float | None) -> str:
    if value is None:
        return "—"
    return f"£{value:.2f}"


def _num(value: float | None, digits: int) -> str:
    if value is None:
        return "—"
    return f"{value:.{digits}f}"


def _pct(value: float | None) -> str:
    if value is None:
        return "—"
    return f"{value * 100:.1f}%"
