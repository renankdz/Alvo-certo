"""Backend application configuration."""

from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
LOG_LEVEL = "INFO"


def get_database_url() -> str:
    return "sqlite:///" + str(BASE_DIR / "data" / "app.db")
