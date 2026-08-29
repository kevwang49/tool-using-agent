"""HTTP GET tool with timeouts, retries, and structured errors."""

from __future__ import annotations

import time
from collections.abc import Callable
from dataclasses import dataclass

import httpx

USER_AGENT = "tool-using-agent/1.0 (+https://books.toscrape.com; educational scrape)"
RETRY_STATUSES = {429, 500, 502, 503, 504}


@dataclass(frozen=True)
class FetchResult:
    url: str
    status: int | None
    body: str
    error: str | None = None


def fetch(
    url: str,
    *,
    timeout: float = 15.0,
    retries: int = 3,
    backoff: float = 0.35,
    client: httpx.Client | None = None,
    sleep: Callable[[float], None] = time.sleep,
) -> FetchResult:
    """GET ``url``. Never raises for a single request; errors land on ``FetchResult``."""
    headers = {"User-Agent": USER_AGENT, "Accept": "text/html,application/xhtml+xml"}
    last_error: str | None = None
    last_status: int | None = None
    last_body = ""
    own_client = client is None
    http = client or httpx.Client(timeout=timeout, follow_redirects=True, headers=headers)
    try:
        for attempt in range(max(1, retries)):
            try:
                response = http.get(url, timeout=timeout, headers=headers)
                last_status = response.status_code
                last_body = response.text
                if response.status_code == 200:
                    return FetchResult(url=url, status=200, body=response.text, error=None)
                last_error = f"HTTP {response.status_code}"
                if response.status_code in RETRY_STATUSES and attempt < retries - 1:
                    sleep(backoff * (attempt + 1))
                    continue
                return FetchResult(url=url, status=response.status_code, body=response.text, error=last_error)
            except httpx.HTTPError as exc:
                last_error = str(exc) or exc.__class__.__name__
                last_status = None
                last_body = ""
                if attempt < retries - 1:
                    sleep(backoff * (attempt + 1))
                    continue
                return FetchResult(url=url, status=None, body="", error=last_error)
    finally:
        if own_client:
            http.close()
    return FetchResult(url=url, status=last_status, body=last_body, error=last_error)
