from __future__ import annotations

import os


def database_url() -> str:
    """SQLite by default; e.g. postgresql+psycopg://... for production."""
    return os.environ.get("DATABASE_URL", "sqlite:///./data/bis.db")


def bis_data_root() -> str:
    """
    Root directory containing:
      - index.json (global)
      - <class_slug>/index.json
      - <class_slug>/<spec_slug>_<role>.json
    """
    return os.environ.get("BIS_DATA_ROOT", "data/wowhead/bis")

