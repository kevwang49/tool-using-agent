from __future__ import annotations

import httpx

from agent.tools.http_fetch import fetch


def test_fetch_retries_then_succeeds():
    attempts = {"n": 0}

    def handler(request: httpx.Request) -> httpx.Response:
        attempts["n"] += 1
        if attempts["n"] < 3:
            return httpx.Response(503, text="busy")
        return httpx.Response(200, text="<html>ok</html>")

    client = httpx.Client(transport=httpx.MockTransport(handler))
    sleeps: list[float] = []
    result = fetch(
        "https://books.toscrape.com/",
        client=client,
        retries=3,
        backoff=0.01,
        sleep=sleeps.append,
    )
    assert result.status == 200
    assert result.error is None
    assert result.body == "<html>ok</html>"
    assert attempts["n"] == 3
    assert sleeps == [0.01, 0.02]


def test_fetch_returns_error_instead_of_raising():
    def handler(_request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("refused")

    client = httpx.Client(transport=httpx.MockTransport(handler))
    result = fetch(
        "https://books.toscrape.com/",
        client=client,
        retries=1,
        sleep=lambda _delay: None,
    )
    assert result.status is None
    assert result.body == ""
    assert result.error
    assert "refused" in result.error or "ConnectError" in result.error
