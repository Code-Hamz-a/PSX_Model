"""Corporate-action adjustment (dividends, bonus shares, right issues, splits).

On an ex-date PSX publishes an adjusted reference price: the row's LDCP (last day
closing price) is lower than the previous session's actual close. For example OGDC
closed at 315.91, went ex-dividend Rs 6, and the next day's LDCP was 309.91.

So for every session t:

    factor_t = ldcp_t / close_(t-1)      (1.0 when nothing happened)

and prices are back-adjusted so the latest prices stay as quoted:

    adj_price_s = price_s * product(factor_t for t > s)

This is the standard multiplicative (CRSP-style) method and makes returns continuous
across corporate actions without needing an external payouts table.

Caveat: PSX is missing the files for some real trading sessions. After such a gap the
LDCP is the close of the missing session, so the LDCP/close gap is a price move, not a
corporate action. Those sessions are detected (many symbols gap on the same day) and
excluded.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

# Relative LDCP/close gap below this is rounding noise, not a corporate action.
MIN_GAP = 0.001
# Factors outside this range are treated as data errors and not applied...
MIN_FACTOR, MAX_FACTOR = 0.05, 1.05
# ...except whole-number increases (2x, 10x): share consolidations / unit changes.
MAX_CONSOLIDATION = 100
CONSOLIDATION_TOLERANCE = 0.005
# On a normal day only a few symbols go ex. If more than this share of symbols show an
# LDCP gap, the previous session's file is missing.
SESSION_GAP_SHARE = 0.15
MIN_SYMBOLS_FOR_GAP_CHECK = 20

# Events whose LDCP factor is applied to earlier prices.
APPLIED_EVENTS = ("marked", "unmarked", "consolidation")
# Events after which the close-to-close return is not a real market return.
INVALID_RETURN_EVENTS = ("suspicious", "missing_session")


def missing_session_dates(eq: pd.DataFrame, gap: pd.Series) -> pd.DatetimeIndex:
    """Dates that directly follow a trading session whose PSX file is missing."""
    stats = gap[eq["prev_close"].notna()].groupby(eq["date"]).agg(["mean", "size"])
    hit = (stats["mean"] > SESSION_GAP_SHARE) & (stats["size"] >= MIN_SYMBOLS_FOR_GAP_CHECK)
    return pd.DatetimeIndex(stats.index[hit])


def _is_consolidation(ratio: pd.Series) -> pd.Series:
    nearest = ratio.round()
    return (
        nearest.between(2, MAX_CONSOLIDATION)
        & ((ratio - nearest).abs() / nearest <= CONSOLIDATION_TOLERANCE)
    )


def detect_corporate_actions(eq: pd.DataFrame) -> pd.DataFrame:
    """Add ``prev_close``, ``adj_event`` and ``adj_ratio`` columns (eq sorted by symbol, date)."""
    eq = eq.copy()
    eq["prev_date"] = eq.groupby("symbol")["date"].shift()
    eq["prev_close"] = eq.groupby("symbol")["close"].shift()
    ratio = eq["ldcp"] / eq["prev_close"]
    gap = (ratio - 1).abs() > MIN_GAP
    has_marker = eq[["ex_dividend", "ex_bonus", "ex_right"]].any(axis=1)

    # Skip rows whose comparison spans a missing session: count of gap dates in (prev, t].
    gap_dates = missing_session_dates(eq, gap).values
    n_gaps = np.searchsorted(gap_dates, eq["date"].values, side="right") - np.searchsorted(
        gap_dates, eq["prev_date"].values, side="right"
    )
    spans_missing = eq["prev_date"].notna() & (n_gaps > 0)

    # Rows a data source marks as not a market move (psx_ai.data.history: price-limit breaches
    # where the limit is unclear). PSX's own files never set it.
    forced = (eq["forced_suspicious"].fillna(False).astype(bool) if "forced_suspicious" in eq
              else pd.Series(False, index=eq.index))

    eq["adj_ratio"] = ratio.where(gap & ~forced)
    eq["adj_event"] = np.select(
        [
            forced,
            ~gap | ratio.isna(),
            spans_missing,
            _is_consolidation(ratio),
            (ratio < MIN_FACTOR) | (ratio > MAX_FACTOR),
            has_marker,
        ],
        ["suspicious", "", "missing_session", "consolidation", "suspicious", "marked"],
        default="unmarked",
    )
    return eq.drop(columns=["prev_date"])


def apply_adjustments(eq: pd.DataFrame, include_unmarked: bool = True) -> pd.DataFrame:
    """Add ``adj_factor``, adjusted OHLC and ``valid_return`` columns.

    ``include_unmarked`` applies LDCP gaps that have no XD/XB/XR marker (mostly splits
    and face-value changes). Suspicious factors are never applied.
    """
    eq = detect_corporate_actions(eq)
    applied = [e for e in APPLIED_EVENTS if include_unmarked or e != "unmarked"]
    step = eq["adj_ratio"].where(eq["adj_event"].isin(applied), 1.0).fillna(1.0)

    # Cumulative product of all *later* factors, per symbol.
    rev_cum = step[::-1].groupby(eq["symbol"][::-1]).cumprod()[::-1]
    eq["adj_factor"] = rev_cum / step

    for col in ["open", "high", "low", "close"]:
        eq[f"adj_{col}"] = eq[col] * eq["adj_factor"]

    # Whether close(t-1) -> close(t) on adjusted prices is a usable market return.
    eq["valid_return"] = (
        eq["close"].notna() & eq["prev_close"].notna()
        & ~eq["adj_event"].isin(INVALID_RETURN_EVENTS)
    )
    return eq


def corporate_action_events(eq: pd.DataFrame) -> pd.DataFrame:
    """One row per detected event, for review and later use as model features."""
    events = eq[eq["adj_event"].isin([*APPLIED_EVENTS, "suspicious"])]
    return events[[
        "date", "symbol", "company_name", "prev_close", "ldcp", "adj_ratio", "adj_event",
        "ex_dividend", "ex_bonus", "ex_right",
    ]].reset_index(drop=True)
