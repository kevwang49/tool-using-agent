# Challenge: Web scraping + data processing pipeline

Build a tool-using agent that fetches a public book catalog, extracts structured fields, cleans the data, runs statistical analysis, and writes a final Markdown report. The agent must use explicit tools for HTTP requests, HTML parsing, and file creation. Orchestration is deterministic: no LLM and no API keys.

## Target

- **Live site:** [https://books.toscrape.com](https://books.toscrape.com) (sandbox intended for scraping).
- **Offline fallback:** HTML fixtures under `fixtures/` so the pipeline still completes when the network is unavailable.

Do not scrape individual product detail pages. Category listing pages plus the sidebar are enough.

## Required tools

| Tool | Responsibility |
|---|---|
| HTTP fetch | `GET` with timeout, retries on 429/5xx, structured errors (never raise on a single URL) |
| HTML parse | Categories from the sidebar; title, price, rating, availability, URL from `article.product_pod` |
| File I/O | Create parent directories; write raw HTML, cleaned JSON (optional), and `report.md` |

## Pipeline

1. Resolve source (`live`, `fixtures`, or `auto`: probe live, fall back to fixtures).
2. Discover categories; honor page and category caps.
3. Extract cards; skip malformed rows and count them.
4. Normalize currency, star ratings, and stock counts; de-dupe by product URL.
5. Compute averages, per-category trends, and anomalies (IQR; z-score when `n >= 8`; high-price + low-stock).
6. Write a Markdown report a reader can use without opening the code.

## Expected report sections

- Run metadata (source, pages, skipped rows, timestamp)
- Executive summary
- Overall statistics
- Category trends
- Anomalies with short explanations
- Methodology and caveats

## Evaluation

- **Tool usage:** HTTP, parse, and file tools are separate and actually called.
- **Error handling:** timeouts, HTTP errors, bad cards, empty scrapes, and unwritable paths are handled; `auto` falls back to fixtures.
- **Report quality:** numbers match the cleaned dataset; anomalies are explained.
- **Autonomy:** the orchestrator chooses live vs fixtures, respects caps, picks anomaly methods from `n`, and still writes a report on a partial dataset.
