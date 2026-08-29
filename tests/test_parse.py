from __future__ import annotations

from agent.paths import default_fixtures_dir
from agent.scraper import scrape_fixtures
from agent.tools.html_parse import parse_categories, parse_listing


def test_parse_categories_skips_books_parent(fixtures_dir):
    html = (fixtures_dir / "index.html").read_text(encoding="utf-8")
    categories = parse_categories(html, "https://fixture.local/")
    names = [item.name for item in categories]
    assert names == ["Travel", "Mystery", "Poetry"]
    assert all(item.url.startswith("https://fixture.local/") for item in categories)
    assert "Books" not in names


def test_parse_listing_extracts_known_travel_cards(sample_html):
    books, next_url, skipped = parse_listing(
        sample_html,
        "Travel",
        "https://fixture.local/travel.html",
    )
    assert skipped == 0
    assert next_url == "https://fixture.local/travel-page-2.html"
    by_title = {item.title: item for item in books}
    assert "It's Only the Himalayas" in by_title
    assert by_title["It's Only the Himalayas"].price_text == "£45.17"
    assert by_title["It's Only the Himalayas"].rating_text == "Two"
    assert "19 available" in by_title["It's Only the Himalayas"].availability_text
    assert by_title["Neither Here nor There: Travels in Europe"].availability_text == "In stock"


def test_parse_listing_skips_card_without_price(fixtures_dir):
    html = (fixtures_dir / "mystery.html").read_text(encoding="utf-8")
    books, next_url, skipped = parse_listing(html, "Mystery", "https://fixture.local/mystery.html")
    assert next_url is None
    assert skipped == 1
    assert len(books) == 6
    assert all(item.price_text.startswith("£") for item in books)


def test_scrape_fixtures_default_caps():
    result = scrape_fixtures(default_fixtures_dir(), max_categories=3, max_pages=1)
    assert result.source == "fixtures"
    assert result.categories_fetched == 3
    assert result.skipped_rows == 1
    assert len(result.books) == 19
    titles = {item.title for item in result.books}
    assert "Rare First Edition Atlas" in titles
    assert "A Year in Provence" not in titles


def test_scrape_fixtures_follows_pagination():
    result = scrape_fixtures(default_fixtures_dir(), max_categories=1, max_pages=2)
    titles = {item.title for item in result.books}
    assert "It's Only the Himalayas" in titles
    assert "A Year in Provence" in titles
    assert result.pages_fetched == 3
    assert result.categories_fetched == 1
