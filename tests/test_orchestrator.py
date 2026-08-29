from __future__ import annotations

from agent.cli import main
from agent.models import PipelineConfig
from agent.orchestrator import run_pipeline
from agent.tools.file_io import write_text
from agent.tools.http_fetch import FetchResult


def _fail(_url: str) -> FetchResult:
    return FetchResult(url=_url, status=None, body="", error="connection timed out")


def test_auto_falls_back_to_fixtures_when_http_fails(fixtures_dir):
    result = run_pipeline(
        PipelineConfig(source="auto", fixtures_dir=fixtures_dir),
        fetch_fn=_fail,
    )
    assert result.context.source == "fixtures"
    assert result.context.fallback_reason is not None
    assert "timed out" in result.context.fallback_reason
    assert result.analysis.count == 19
    assert result.report["summary"]["count"] == 19
    assert result.context.skipped_rows == 1


def test_live_empty_keeps_live_source(fixtures_dir):
    result = run_pipeline(
        PipelineConfig(source="live", fixtures_dir=fixtures_dir),
        fetch_fn=_fail,
    )
    assert result.context.source == "live"
    assert result.analysis.count == 0
    assert result.context.fetch_errors


def test_fixtures_source_does_not_call_http(fixtures_dir):
    calls: list[str] = []

    def boom(url: str) -> FetchResult:
        calls.append(url)
        return _fail(url)

    result = run_pipeline(
        PipelineConfig(source="fixtures", fixtures_dir=fixtures_dir),
        fetch_fn=boom,
    )
    assert calls == []
    assert result.context.source == "fixtures"
    assert result.analysis.count == 19


def test_raw_dir_writes_cleaned_json(tmp_path, fixtures_dir):
    raw_dir = tmp_path / "raw"
    run_pipeline(
        PipelineConfig(source="fixtures", fixtures_dir=fixtures_dir, raw_dir=raw_dir),
    )
    cleaned = raw_dir / "cleaned_books.json"
    assert cleaned.is_file()
    assert "Rare First Edition Atlas" in cleaned.read_text(encoding="utf-8")
    assert (raw_dir / "index.html").is_file()


def test_cli_writes_fixture_report(tmp_path, fixtures_dir):
    out = tmp_path / "nested" / "report.md"
    code = main(
        [
            "--source",
            "fixtures",
            "--fixtures-dir",
            str(fixtures_dir),
            "--out",
            str(out),
        ]
    )
    assert code == 0
    text = out.read_text(encoding="utf-8")
    assert "# Book Catalog Analysis Report" in text
    assert "Rare First Edition Atlas" in text


def test_cli_live_empty_exits_one(tmp_path, fixtures_dir, monkeypatch):
    monkeypatch.setattr("agent.orchestrator.fetch", _fail)
    out = tmp_path / "report.md"
    code = main(
        [
            "--source",
            "live",
            "--fixtures-dir",
            str(fixtures_dir),
            "--out",
            str(out),
        ]
    )
    assert code == 1
    assert out.is_file()


def test_write_text_creates_parents(tmp_path):
    path = tmp_path / "a" / "b" / "note.txt"
    write_text(path, "ok\n")
    assert path.read_text(encoding="utf-8") == "ok\n"
