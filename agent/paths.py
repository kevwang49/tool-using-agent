from pathlib import Path


def project_root() -> Path:
    """Return the repository root (parent of ``agent/``)."""
    return Path(__file__).resolve().parents[1]


def default_fixtures_dir() -> Path:
    return project_root() / "fixtures"
