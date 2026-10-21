"""Package code + data for training on Google Colab.

Creates dist/colab_bundle.zip (upload it to Google Drive, folder PSX_AI):
    src/, configs/, pyproject.toml, README.md, notebooks/train_dl_colab.ipynb
    data/processed/dl_dataset.parquet           compact features + labels
    data/processed/oos_predictions_h*.parquet   LightGBM results, for the comparison

Usage::

    psx-export-colab               # full bundle (code + data), ~135 MB
    psx-export-colab --code-only   # dist/colab_code.zip, ~100 KB: code changes only
"""

from __future__ import annotations

import argparse
import zipfile
from pathlib import Path

import pandas as pd

from psx_ai.config import PROJECT_ROOT, data_path, load_config
from psx_ai.dl.data import dl_columns, export_dl_dataset
from psx_ai.logging_utils import get_logger

log = get_logger(__name__)

CODE_PATHS = ["src", "configs", "pyproject.toml", "README.md", "notebooks/train_dl_colab.ipynb"]
SKIP_PARTS = {"__pycache__", ".pytest_cache"}


def _code_files() -> list[Path]:
    files = []
    for entry in CODE_PATHS:
        p = PROJECT_ROOT / entry
        candidates = [p] if p.is_file() else sorted(p.rglob("*"))
        files += [
            f for f in candidates
            if f.is_file() and not SKIP_PARTS & set(f.parts) and ".egg-info" not in str(f)
        ]
    return files


def build_bundle(out: Path) -> Path:
    horizons = load_config("dl")["horizons"]
    processed = data_path("processed")

    log.info("Building compact dl_dataset.parquet")
    features = pd.read_parquet(processed / "features.parquet", columns=dl_columns(horizons))
    dl = export_dl_dataset(features, horizons)
    dl_file = processed / "dl_dataset.parquet"
    dl.to_parquet(dl_file, index=False)
    log.info("dl_dataset: %d rows, %d symbols, %.0f MB", len(dl), dl["symbol"].nunique(),
             dl_file.stat().st_size / 1e6)

    data_files = [dl_file, *sorted(processed.glob("oos_predictions_h*.parquet"))]
    out.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as zf:
        for f in _code_files() + data_files:
            zf.write(f, f.relative_to(PROJECT_ROOT).as_posix())
    log.info("Wrote %s (%.0f MB). Upload it to Google Drive > PSX_AI/", out, out.stat().st_size / 1e6)
    return out


def build_code_bundle(out: Path) -> Path:
    """Code only, unpacked in Colab on top of the full bundle (no need to re-upload data)."""
    out.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as zf:
        for f in _code_files():
            zf.write(f, f.relative_to(PROJECT_ROOT).as_posix())
    log.info("Wrote %s (%.0f KB). Upload it to Google Drive > PSX_AI/", out, out.stat().st_size / 1e3)
    return out


def main() -> None:
    parser = argparse.ArgumentParser(description="Bundle code and data for Google Colab")
    parser.add_argument("--out", type=Path)
    parser.add_argument("--code-only", action="store_true", help="only code, for updates")
    args = parser.parse_args()
    if args.code_only:
        build_code_bundle(args.out or PROJECT_ROOT / "dist" / "colab_code.zip")
    else:
        build_bundle(args.out or PROJECT_ROOT / "dist" / "colab_bundle.zip")


if __name__ == "__main__":
    main()
