from __future__ import annotations

from agent.models import Book, RawBook


def raw_book(
    *,
    title: str = "A Light in the Attic",
    price_text: str = "£51.77",
    rating_text: str = "Three",
    availability_text: str = "In stock (22 available)",
    url: str = "https://books.toscrape.com/a-light-in-the-attic.html",
    category: str = "Poetry",
) -> RawBook:
    return RawBook(
        title=title,
        price_text=price_text,
        rating_text=rating_text,
        availability_text=availability_text,
        url=url,
        category=category,
    )


def book(
    *,
    title: str = "A Light in the Attic",
    price: float = 20.0,
    currency: str = "GBP",
    rating: int = 3,
    in_stock: bool = True,
    stock_count: int | None = 10,
    url: str = "https://example.test/book",
    category: str = "Travel",
) -> Book:
    return Book(
        title=title,
        price=price,
        currency=currency,
        rating=rating,
        in_stock=in_stock,
        stock_count=stock_count,
        url=url,
        category=category,
    )
