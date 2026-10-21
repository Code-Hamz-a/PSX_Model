"""Project paths and YAML config loading."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

PROJECT_ROOT = Path(__file__).resolve().parents[2]
CONFIG_DIR = PROJECT_ROOT / "configs"


def load_config(name: str = "data") -> dict[str, Any]:
    """Load ``configs/<name>.yaml``."""
    with open(CONFIG_DIR / f"{name}.yaml", encoding="utf-8") as f:
        return yaml.safe_load(f)


def data_path(kind: str) -> Path:
    """Absolute path of a data folder: raw, interim, processed or external."""
    cfg = load_config("data")
    path = PROJECT_ROOT / cfg["paths"][kind]
    path.mkdir(parents=True, exist_ok=True)
    return path
