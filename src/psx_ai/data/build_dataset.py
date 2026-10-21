"""Build analysis-ready datasets from raw PSX files.

Outputs:
    data/interim/market_summary_all.parquet   every row of every file (all instruments)
    data/processed/eod_equities.parquet       equities, one row per (symbol, date),
                                              raw + corporate-action-adjusted OHLC
    data/processed/corporate_actions.parquet  detected dividend/bonus/right/split events
    data/processed/symbols.parquet            symbol master incl. delisted symbols
    reports/data_quality.md                   data quality report

Usage::

    psx-build-dataset
"""

from __future__ import annotations

import argparse

import pandas as pd

from psx_ai.config import data_path
from psx_ai.data.adjustments import apply_adjustments, corporate_action_events
from psx_ai.data.download import market_summary_dir
from psx_ai.data.parsers import parse_market_summary
from psx_ai.data.quality import write_quality_report
from psx_ai.data.symbols import build_symbol_master
from psx_ai.logging_utils import get_logger

log = get_logger(__name__)


def load_all_raw() -> pd.DataFrame:
    files = sorted(market_summary_dir().glob("*/*.Z"))
    if not files:
        raise FileNotFoundError("No raw files found. Run `psx-download` first.")

    frames, failed = [], []
    for path in files:
        try:
            frames.append(parse_market_summary(path))
        except Exception as exc:  # keep going; report bad files at the end
            failed.append((path.name, str(exc)))
    if failed:
        log.warning("%d files could not be parsed: %s", len(failed), failed[:10])
    log.info("Parsed %d files", len(frames))
    return pd.concat(frames, ignore_index=True)


# A close that jumps by this multiple and straight back the next session is a bad print.
BAD_PRINT_MULTIPLE = 2.0


def flag_bad_prints(eq: pd.DataFrame) -> pd.Series:
    """Rows whose close is far off from both neighbours, in opposite directions.

    Example: MUREB closed ~1,200 on 2016-09-08 and 2016-09-15 but 77.43 on 2016-09-09.
    """
    close = eq.groupby("symbol")["close"]
    up_prev = eq["close"] / close.shift()
    up_next = close.shift(-1) / eq["close"]
    m = BAD_PRINT_MULTIPLE
    return ((up_prev < 1 / m) & (up_next > m)) | ((up_prev > m) & (up_next < 1 / m))


def clean_equities(df: pd.DataFrame) -> pd.DataFrame:
    eq = df[df["instrument_type"] == "equity"].copy()

    # No trade that day: PSX reports zero prices. Keep the row (useful for liquidity
    # features) but mark it, and blank out prices so they are not used as real quotes.
    eq["traded"] = eq["volume"] > 0
    zero_price = eq[["open", "high", "low", "close"]].le(0).any(axis=1)
    eq.loc[zero_price, ["open", "high", "low"]] = pd.NA
    eq.loc[eq["close"] <= 0, "close"] = pd.NA

    eq = (
        eq.drop(columns=["instrument_type"])
        .drop_duplicates(subset=["symbol", "date"], keep="last")
        .sort_values(["symbol", "date"])
        .reset_index(drop=True)
    )

    eq["bad_price"] = flag_bad_prints(eq)
    eq.loc[eq["bad_price"], ["open", "high", "low", "close", "ldcp"]] = pd.NA
    if eq["bad_price"].any():
        log.info("Blanked %d bad price prints", int(eq["bad_price"].sum()))
    return eq


def build() -> None:
    raw = load_all_raw()
    interim = data_path("interim") / "market_summary_all.parquet"
    raw.to_parquet(interim, index=False)
    log.info("Wrote %s (%d rows)", interim, len(raw))

    eq = apply_adjustments(clean_equities(raw))
    events = corporate_action_events(eq)
    symbols = build_symbol_master(eq)

    processed = data_path("processed")
    eq.to_parquet(processed / "eod_equities.parquet", index=False)
    events.to_parquet(processed / "corporate_actions.parquet", index=False)
    symbols.to_parquet(processed / "symbols.parquet", index=False)
    log.info(
        "Wrote eod_equities (%d rows, %d symbols, %s to %s), %d corporate actions",
        len(eq), eq["symbol"].nunique(), eq["date"].min().date(), eq["date"].max().date(),
        len(events),
    )
    log.info("Quality report: %s", write_quality_report(eq, symbols, events))


def main() -> None:
    argparse.ArgumentParser(description="Build datasets from raw PSX files").parse_args()
    build()


if __name__ == "__main__":
    main()
