"""Try 12 (Test H): join the 2003-2013 ksestocks market summaries to the PSX files.

The ksestocks rows are turned into PSX's raw format (psx_ai.data.parsers) with the rules in
configs/data.yaml ``ksestocks.history``, which were fixed before any model result:

- LDCP = close - change. That change is against the actual previous close, so ex-dates are not
  in it. A drop beyond the daily lower limit (5% or Re 1, whichever is higher) cannot be trading,
  so it is taken as a corporate action: LDCP = close / (1 + the day's median move of the other
  stocks). In the period where the limit is unclear (mid-2008 to mid-2009) such a row is marked
  suspicious instead. Payouts smaller than the limit stay unadjusted;
- a close outside [low, high] with change 0 is stale: its prices are blanked, the row is kept;
- a day with fewer than ``min_rows_per_day`` rows, outside the 2008 price floor, is an
  incomplete page and dropped (the corporate-action step then treats it as a missing session);
- sector: the symbol's latest PSX code wins (symbol master); symbols that only traded before
  2014 get the code of their sector name.

Then the same steps as the live data run: clean_equities, corporate-action adjustment, symbol
master and features. Everything is written to data/processed/history/, so the live files are
not touched.

Usage::

    python -m psx_ai.data.history
"""

from __future__ import annotations

import argparse
import re
from pathlib import Path

import pandas as pd

from psx_ai.config import data_path, load_config
from psx_ai.data.adjustments import apply_adjustments, corporate_action_events
from psx_ai.data.build_dataset import clean_equities
from psx_ai.data.parsers import COLUMNS as RAW_COLUMNS
from psx_ai.data.symbols import build_symbol_master
from psx_ai.features.build import build_features
from psx_ai.logging_utils import get_logger

log = get_logger(__name__)

KSESTOCKS_FILE = "ksestocks_market_summary.parquet"
PSX_RAW_FILE = "market_summary_all.parquet"
# A price this far outside [low, high] is not rounding (prices are quoted to the paisa).
PRICE_TOLERANCE = 0.005


def history_dir() -> Path:
    path = data_path("processed") / "history"
    path.mkdir(parents=True, exist_ok=True)
    return path


def _norm(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", str(name).lower()).strip()


def sector_codes_by_name(sectors: dict[str, str], aliases: dict[str, str]) -> dict[str, str]:
    """Normalized sector name -> PSX sector code."""
    codes = {_norm(name): code for code, name in sectors.items()}
    codes.update({_norm(name): code for name, code in aliases.items()})
    return codes


def ks_to_raw(ks: pd.DataFrame, sectors: dict[str, str], rules: dict) -> tuple[pd.DataFrame, dict]:
    """ksestocks rows in PSX's raw format, and counts of what each rule changed."""
    df = ks.copy()
    df["date"] = pd.to_datetime(df["date"]).astype("datetime64[us]")

    rows = df.groupby("date").size()
    floor_start, floor_end = (pd.Timestamp(d) for d in rules["floor_period"])
    in_floor = (rows.index >= floor_start) & (rows.index <= floor_end)
    incomplete = rows.index[(rows < rules["min_rows_per_day"]) & ~in_floor]
    df = df[~df["date"].isin(incomplete)].copy()

    df["ldcp"] = df["close"] - df["change"]
    priced = (df["high"] > 0) & (df["low"] > 0)
    outside = priced & ((df["close"] > df["high"] + PRICE_TOLERANCE) | (df["close"] < df["low"] - PRICE_TOLERANCE))
    stale = outside & (df["change"] == 0)
    df.loc[stale, ["open", "high", "low", "close", "ldcp"]] = float("nan")

    breach, unclear = limit_breaches(df, rules)
    # That day's median move of the other stocks: the breaching stock is assumed to have moved
    # the same against its (unknown) adjusted reference price.
    move = df["change"] / df["ldcp"]
    median_move = move.where(~breach & df["ldcp"].gt(0)).groupby(df["date"]).transform("median").fillna(0.0)
    adjust = breach & ~unclear
    df.loc[adjust, "ldcp"] = df.loc[adjust, "close"] / (1 + median_move[adjust])
    df["forced_suspicious"] = breach & unclear

    codes = sector_codes_by_name(sectors, rules.get("sector_aliases", {}))
    df["sector_code"] = df["sector"].map(lambda s: codes.get(_norm(s)))
    df["company_name"] = df["company_name"].where(df["company_name"].str.strip() != "", pd.NA)
    for col in ["ex_dividend", "ex_bonus", "ex_right"]:
        df[col] = False
    df["instrument_type"] = "equity"
    df["volume"] = df["volume"].astype("int64")

    stats = {
        "ksestocks_rows": len(ks),
        "incomplete_days_dropped": [d.date().isoformat() for d in incomplete],
        "stale_close_rows": int(stale.sum()),
        "close_outside_range_with_change_kept": int((outside & ~stale).sum()),
        "limit_breaches_adjusted": int(adjust.sum()),
        "limit_breaches_suspicious": int((breach & unclear).sum()),
        "rows_without_sector": int(df["sector_code"].isna().sum()),
        "rows_out": len(df),
    }
    return df[[*RAW_COLUMNS, "ex_dividend", "ex_bonus", "ex_right", "instrument_type", "forced_suspicious"]], stats


def limit_breaches(df: pd.DataFrame, rules: dict) -> tuple[pd.Series, pd.Series]:
    """Drops beyond the daily lower price limit, and whether the row is in the unclear period.

    The limit is ``down_pct`` of the previous close or ``min_rupees``, whichever is higher.
    """
    lim = rules["price_limit"]
    prev = df["ldcp"]
    allowed = pd.concat([prev * (lim["down_pct"] + lim["tolerance_pct"]) / 100,
                         pd.Series(lim["min_rupees"] + lim["tolerance_rupees"], index=df.index)], axis=1).max(axis=1)
    breach = prev.gt(0) & df["close"].notna() & (-df["change"] > allowed)
    start, end = (pd.Timestamp(d) for d in rules["price_limit_unclear"])
    unclear = (df["date"] >= start) & (df["date"] <= end)
    return breach, unclear


def build() -> dict:
    rules = load_config("data")["ksestocks"]["history"]
    sectors = load_config("sectors")["sectors"]
    interim = data_path("interim")
    psx = pd.read_parquet(interim / PSX_RAW_FILE)
    ks = pd.read_parquet(interim / KSESTOCKS_FILE)
    ks = ks[pd.to_datetime(ks["date"]) < psx["date"].min()]

    old, stats = ks_to_raw(ks, sectors, rules)
    raw = pd.concat([old, psx.assign(forced_suspicious=False)[old.columns]], ignore_index=True)
    eq = apply_adjustments(clean_equities(raw))
    events = corporate_action_events(eq)
    symbols = build_symbol_master(eq)

    out = history_dir()
    eq.to_parquet(out / "eod_equities.parquet", index=False)
    events.to_parquet(out / "corporate_actions.parquet", index=False)
    symbols.to_parquet(out / "symbols.parquet", index=False)
    old_eq = eq[eq["date"] < psx["date"].min()]
    stats.update({
        "eod_rows": len(eq), "eod_rows_before_2014": len(old_eq), "symbols": int(eq["symbol"].nunique()),
        "corporate_actions_before_2014": int((events["date"] < psx["date"].min()).sum()),
        "adj_events_before_2014": old_eq["adj_event"].value_counts().to_dict(),
    })
    log.info("History data: %s", stats)
    build_features(out)
    return stats


def main() -> None:
    argparse.ArgumentParser(description="Join 2003-2013 ksestocks data to the PSX files (Try 12)").parse_args()
    build()


if __name__ == "__main__":
    main()
