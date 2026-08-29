"""Local web UI over the same scrape-analyze pipeline as the CLI."""

from __future__ import annotations

import os
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, PlainTextResponse
from fastapi.templating import Jinja2Templates

from agent.models import PipelineConfig
from agent.orchestrator import run_pipeline
from agent.paths import default_fixtures_dir

TEMPLATE_DIR = Path(__file__).resolve().parent / "templates"
templates = Jinja2Templates(directory=str(TEMPLATE_DIR))

app = FastAPI(title="Book Catalog Analysis")


def pipeline_config_from_env() -> PipelineConfig:
    fixtures = os.environ.get("AGENT_FIXTURES_DIR")
    return PipelineConfig(
        source=os.environ.get("AGENT_SOURCE", "auto"),
        base_url=os.environ.get("AGENT_BASE_URL", "https://books.toscrape.com/"),
        max_categories=int(os.environ.get("AGENT_MAX_CATEGORIES", "3")),
        max_pages=int(os.environ.get("AGENT_MAX_PAGES", "1")),
        fixtures_dir=Path(fixtures) if fixtures else default_fixtures_dir(),
    )


def _run():
    return run_pipeline(pipeline_config_from_env())


@app.get("/", response_class=HTMLResponse)
def index(request: Request) -> HTMLResponse:
    result = _run()
    return templates.TemplateResponse(
        request,
        "index.html",
        {"report": result.report},
    )


@app.get("/api/report")
def api_report() -> dict:
    return _run().report


@app.get("/report.md", response_class=PlainTextResponse)
def download_markdown() -> PlainTextResponse:
    result = _run()
    return PlainTextResponse(result.report["markdown"], media_type="text/markdown")


def main() -> None:
    import uvicorn

    uvicorn.run(
        "agent.web.app:app",
        host="0.0.0.0",
        port=8000,
        reload=False,
    )


if __name__ == "__main__":
    main()
