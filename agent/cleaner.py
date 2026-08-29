"""Normalize scraped cards into a de-duplicated book dataset."""

from __future__ import annotations

import re

from agent.models import Book, CleanResult, RawBook

RATING_WORDS = {"One": 1, "Two": 2, "Three": 3, "Four": 4, "Five": 5}
CURRENCY_BY_SYMBOL = {"£": "GBP", "$": "USD", "€": "EUR"}
PRICE_RE = re.compile(r"([£$€])\s*([0-9][0-9,]*(?:\.[0-9]+)?)")
STOCK_RE = re.compile(r"\((\d+)\s+available\)", re.IGNORECASE)


def clean_books(raw_books: list[RawBook]) -> CleanResult:
    books: list[Book] = []
    skipped = 0
    seen_urls: set[str] = set()
    for raw in raw_books:
        book = _clean_one(raw)
        if book is None:
            skipped += 1
            continue
        if book.url in seen_urls:
            continue
        seen_urls.add(book.url)
        books.append(book)
    return CleanResult(books=books, skipped_rows=skipped)


def _clean_one(raw: RawBook) -> Book | None:
    title = raw.title.strip()
    if not title:
        return None
    url = raw.url.strip()
    if not url:
        return None
    match = PRICE_RE.search(raw.price_text.replace("\xa0", " "))
    if match is None:
        return None
    symbol, amount_text = match.group(1), match.group(2).replace(",", "")
    try:
        price = float(amount_text)
    except ValueError:
        return None
    rating = RATING_WORDS.get(raw.rating_text.strip())
    if rating is None:
        return None
    availability = raw.availability_text.strip()
    lowered = availability.casefold()
    in_stock = "in stock" in lowered
    stock_match = STOCK_RE.search(availability)
    if stock_match:
        stock_count: int | None = int(stock_match.group(1))
    elif in_stock:
        stock_count = None
    else:
        stock_count = 0
        in_stock = False
    return Book(
        title=title,
        price=price,
        currency=CURRENCY_BY_SYMBOL.get(symbol, "GBP"),
        rating=rating,
        in_stock=in_stock,
        stock_count=stock_count,
        url=url,
        category=raw.category.strip() or "Unknown",
    )
