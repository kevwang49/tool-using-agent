# Book Catalog Analysis Agent

Deterministic tool-using agent that scrapes a public book catalog, cleans the records, runs statistical analysis, and writes a Markdown report. The same pipeline powers a small local web UI.

Live target: [books.toscrape.com](https://books.toscrape.com) (a sandbox meant for scraping). If the host is unreachable, `auto` mode falls back to HTML fixtures under `fixtures/`.

## Quick start

```bash
python -m pip install -r requirements.txt
python -m pip install -e .
python -m agent --source fixtures --out output/report.md
python -m agent.web
```

The UI listens on `http://127.0.0.1:8000`. Tests: `python -m pytest`.

Useful flags:

```bash
python -m agent --source auto --max-categories 3 --max-pages 1 --out output/report.md
python -m agent --source live --raw-dir output/raw --out output/report.md
```

Set `AGENT_SOURCE=fixtures` when running the UI offline.

## Extracted fields

| Field | Source | Cleaned form |
|---|---|---|
| `title` | card `h3 a` title | stripped text |
| `price` | `.price_color` (`£51.77`) | float + `currency` (`GBP`) |
| `rating` | `.star-rating One`–`Five` | integer 1–5 |
| `in_stock` / `stock_count` | `.availability` | bool; `N` from `In stock (N available)` when present |
| `url` | product href | absolute URL |
| `category` | sidebar listing being crawled | category name |

Listing pages plus the category sidebar are enough. Product detail pages are not fetched. Malformed cards are skipped and counted in `skipped_rows`. Duplicate product URLs are dropped.

## Analysis

| Check | Rule |
|---|---|
| Overall | count, mean/median/stdev price, mean rating, in-stock rate |
| Trends | per-category mean price, mean rating, count (sorted by mean price) |
| `PRICE_IQR` | price outside a 1.5× IQR fence (`n ≥ 4`) |
| `PRICE_ZSCORE` | absolute z-score ≥ 2.5 (`n ≥ 8`) |
| `HIGH_PRICE_LOW_STOCK` | price ≥ median and stock count ≤ 2 |

Caps default to 3 categories and 1 page each so Docker and local runs stay small. Increase `--max-categories` / `--max-pages` for a wider crawl.

## Markdown report

The file written to `--out` includes run metadata (live vs fixtures, pages, skipped rows), an executive summary, overall stats, category trends, explained anomalies, and methodology. The UI reads the same structured report via `GET /api/report` and offers `/report.md` as a download.

## Docker

```bash
docker build -f docker/Dockerfile -t tool-using-agent .
docker run --rm -v ${PWD}/output:/out tool-using-agent
docker run --rm -p 8000:8000 -e AGENT_SOURCE=fixtures tool-using-agent python -m agent.web
```

The default image command writes `/out/report.md`. Fixtures are copied into the image so the command succeeds without network access.
