"""Daily panel on a common session calendar, plus the point-in-time liquid universe.

Older PSX files only list symbols that traded, so a symbol can be missing on some
sessions. Every symbol is reindexed onto the full session calendar between its first and
last appearance: prices are carried forward and volume is 0 on sessions it did not trade.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

PANEL_COLUMNS = [
    "symbol", "date", "sector_code",
    "adj_open", "adj_high", "adj_low", "adj_close", "close", "volume",
    "traded", "suspicious",
]


def build_panel(eq: pd.DataFrame, symbols: pd.DataFrame, exclude_sectors: list[str]) -> pd.DataFrame:
    sector = symbols.set_index("symbol")["sector_code"]
    eq = eq[~eq["symbol"].map(sector).isin(exclude_sectors)].copy()
    eq["sector_code"] = eq["symbol"].map(sector)
    eq["suspicious"] = eq["adj_event"].eq("suspicious")

    sessions = pd.DatetimeIndex(np.sort(eq["date"].unique()))
    frames = []
    for sym, g in eq.groupby("symbol", sort=False):
        g = g.set_index("date")
        cal = sessions[(sessions >= g.index[0]) & (sessions <= g.index[-1])]
        g = g.reindex(cal)
        g["symbol"] = sym
        g["sector_code"] = g["sector_code"].ffill()
        g["volume"] = g["volume"].fillna(0)
        g["traded"] = g["traded"].fillna(False).astype(bool) & g["adj_close"].notna()
        g["suspicious"] = g["suspicious"].fillna(False).astype(bool)
        # Price columns: carry the last close forward when there was no trade.
        g["adj_close"] = g["adj_close"].ffill()
        g["close"] = g["close"].ffill()
        for col in ["adj_open", "adj_high", "adj_low"]:
            g[col] = g[col].fillna(g["adj_close"])
        frames.append(g.rename_axis("date").reset_index()[PANEL_COLUMNS])

    panel = pd.concat(frames, ignore_index=True)
    return panel.sort_values(["symbol", "date"]).reset_index(drop=True)


def add_universe(panel: pd.DataFrame, top_n: int, lookback: int, min_trade_ratio: float) -> pd.DataFrame:
    """``in_universe`` = liquid on day t using only data up to and including t."""
    panel = panel.copy()
    g = panel.groupby("symbol", sort=False)
    traded_value = (panel["close"] * panel["volume"]).where(panel["traded"], 0.0)
    panel["med_traded_value"] = (
        traded_value.groupby(panel["symbol"]).rolling(lookback, min_periods=lookback).median()
        .reset_index(level=0, drop=True)
    )
    panel["trade_ratio"] = (
        g["traded"].rolling(lookback, min_periods=lookback).mean().reset_index(level=0, drop=True)
    )
    eligible = (panel["trade_ratio"] >= min_trade_ratio) & panel["traded"]
    rank = panel["med_traded_value"].where(eligible).groupby(panel["date"]).rank(ascending=False)
    panel["in_universe"] = rank <= top_n
    return panel
