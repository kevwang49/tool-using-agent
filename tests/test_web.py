from __future__ import annotations

from fastapi.testclient import TestClient

from agent.web.app import app


def test_index_renders_fixture_summary(monkeypatch, fixtures_dir):
    monkeypatch.setenv("AGENT_SOURCE", "fixtures")
    monkeypatch.setenv("AGENT_FIXTURES_DIR", str(fixtures_dir))
    client = TestClient(app)
    response = client.get("/")
    assert response.status_code == 200
    body = response.text
    assert "Book Catalog Analysis" in body
    assert "Anomalies" in body
    assert "Rare First Edition Atlas" in body
    assert "Download Markdown" in body


def test_api_report_has_summary_count(monkeypatch, fixtures_dir):
    monkeypatch.setenv("AGENT_SOURCE", "fixtures")
    monkeypatch.setenv("AGENT_FIXTURES_DIR", str(fixtures_dir))
    client = TestClient(app)
    response = client.get("/api/report")
    assert response.status_code == 200
    payload = response.json()
    assert payload["summary"]["count"] == 19
    assert payload["summary"]["count"] == len(payload["books"])
    assert payload["input"]["source"] == "fixtures"
    assert payload["anomalies"]
    assert "# Book Catalog Analysis Report" in payload["markdown"]


def test_markdown_download(monkeypatch, fixtures_dir):
    monkeypatch.setenv("AGENT_SOURCE", "fixtures")
    monkeypatch.setenv("AGENT_FIXTURES_DIR", str(fixtures_dir))
    client = TestClient(app)
    response = client.get("/report.md")
    assert response.status_code == 200
    assert "text/markdown" in response.headers["content-type"]
    assert "## Methodology" in response.text
