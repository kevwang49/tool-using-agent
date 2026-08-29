from __future__ import annotations

from pathlib import Path

import pytest

from agent.paths import default_fixtures_dir


@pytest.fixture
def fixtures_dir() -> Path:
    return default_fixtures_dir()


@pytest.fixture
def sample_html(fixtures_dir: Path) -> str:
    return (fixtures_dir / "travel.html").read_text(encoding="utf-8")
