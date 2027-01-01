"""Build the model dataset: panel -> universe -> features -> labels.

Output: data/processed/features.parquet (one row per symbol and session)

Usage::

    psx-build-features
"""

from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd

from psx_ai.config import data_path, load_config
from psx_ai.features.labels import add_labels
from psx_ai.features.panel import add_universe, build_panel
from psx_ai.features.technical import add_market_features, add_technical_features
from psx_ai.logging_utils import get_logger

log = get_logger(__name__)

FEATURES_FILE = "features.parquet"


def build_features(processed: Path | None = None) -> pd.DataFrame:
    """Read eod_equities and symbols from ``processed`` and write the features file there.

    ``processed`` defaults to data/processed (the live files).
    """
    cfg = load_config("model")
    processed = processed or data_path("processed")
    eq = pd.read_parquet(processed / "eod_equities.parquet")
    symbols = pd.read_parquet(processed / "symbols.parquet")

    panel = build_panel(eq, symbols, cfg["universe"]["exclude_sectors"])
    log.info("Panel: %d rows, %d symbols", len(panel), panel["symbol"].nunique())

    u = cfg["universe"]
    panel = add_universe(panel, u["top_n"], u["lookback"], u["min_trade_ratio"])
    log.info("Universe: %.0f symbols per day on average",
             panel.groupby("date")["in_universe"].sum().mean())

    panel = add_technical_features(panel)
    panel = add_market_features(panel)
    panel = add_labels(panel, cfg["label"]["horizons"], cfg["label"]["entry_delay"])

    path = processed / FEATURES_FILE
    panel.to_parquet(path, index=False)
    log.info("Wrote %s (%d rows, %d columns)", path, len(panel), panel.shape[1])
    return panel


def main() -> None:
    argparse.ArgumentParser(description="Build features and labels").parse_args()
    build_features()


if __name__ == "__main__":
    main()
