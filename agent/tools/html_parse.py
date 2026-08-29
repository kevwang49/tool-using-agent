"""HTML parsing tool for category sidebars and listing cards."""

from __future__ import annotations

from urllib.parse import urljoin

from bs4 import BeautifulSoup

from agent.models import Category, RawBook


def parse_categories(html: str, base_url: str) -> list[Category]:
    soup = BeautifulSoup(html, "html.parser")
    sidebar = soup.select_one(".side_categories")
    if sidebar is None:
        return []
    categories: list[Category] = []
    for anchor in sidebar.select("ul ul li a"):
        name = anchor.get_text(strip=True)
        href = (anchor.get("href") or "").strip()
        if not name or not href:
            continue
        if name.casefold() == "books":
            continue
        categories.append(Category(name=name, url=urljoin(base_url, href)))
    return categories


def parse_listing(html: str, category: str, page_url: str) -> tuple[list[RawBook], str | None, int]:
    """Return ``(books, next_page_url, skipped_cards)`` from a catalog listing page."""
    soup = BeautifulSoup(html, "html.parser")
    books: list[RawBook] = []
    skipped = 0
    for article in soup.select("article.product_pod"):
        book = _parse_card(article, category, page_url)
        if book is None:
            skipped += 1
            continue
        books.append(book)

    next_url: str | None = None
    next_anchor = soup.select_one("li.next a")
    if next_anchor is not None:
        href = (next_anchor.get("href") or "").strip()
        if href:
            next_url = urljoin(page_url, href)
    return books, next_url, skipped


def _parse_card(article, category: str, page_url: str) -> RawBook | None:
    try:
        title_el = article.select_one("h3 a")
        price_el = article.select_one(".price_color")
        if title_el is None or price_el is None:
            return None
        title = (title_el.get("title") or title_el.get_text(strip=True) or "").strip()
        href = (title_el.get("href") or "").strip()
        if not title:
            return None
        rating_el = article.select_one(".star-rating")
        rating_text = ""
        if rating_el is not None:
            classes = [c for c in rating_el.get("class", []) if c != "star-rating"]
            rating_text = classes[0] if classes else ""
        avail_el = article.select_one(".availability")
        availability = avail_el.get_text(" ", strip=True) if avail_el is not None else ""
        return RawBook(
            title=title,
            price_text=price_el.get_text(strip=True),
            rating_text=rating_text,
            availability_text=availability,
            url=urljoin(page_url, href) if href else "",
            category=category,
        )
    except (TypeError, AttributeError, ValueError):
        return None
