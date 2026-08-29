from __future__ import annotations

from tests.helpers import raw_book

from agent.cleaner import clean_books


def test_cleaner_maps_rating_currency_and_stock():
    result = clean_books(
        [
            raw_book(
                title="  A Light in the Attic  ",
                price_text="£51.77",
                rating_text="Three",
                availability_text="In stock (22 available)",
            )
        ]
    )
    assert result.skipped_rows == 0
    book = result.books[0]
    assert book.title == "A Light in the Attic"
    assert book.price == 51.77
    assert book.currency == "GBP"
    assert book.rating == 3
    assert book.in_stock is True
    assert book.stock_count == 22


def test_cleaner_stock_without_count_and_out_of_stock():
    in_stock = clean_books([raw_book(availability_text="In stock", url="https://example.test/a")])
    assert in_stock.books[0].in_stock is True
    assert in_stock.books[0].stock_count is None

    missing = clean_books(
        [raw_book(availability_text="Out of stock", url="https://example.test/b")]
    )
    assert missing.books[0].in_stock is False
    assert missing.books[0].stock_count == 0


def test_cleaner_skips_empty_title_and_bad_price():
    result = clean_books(
        [
            raw_book(title="   ", url="https://example.test/empty"),
            raw_book(price_text="free", url="https://example.test/free"),
            raw_book(rating_text="Unknown", url="https://example.test/rating"),
        ]
    )
    assert result.books == []
    assert result.skipped_rows == 3


def test_cleaner_dedupes_by_url():
    first = raw_book(title="First", price_text="£10.00", url="https://example.test/same")
    second = raw_book(title="Second", price_text="£99.00", url="https://example.test/same")
    result = clean_books([first, second])
    assert len(result.books) == 1
    assert result.books[0].title == "First"
    assert result.skipped_rows == 0
