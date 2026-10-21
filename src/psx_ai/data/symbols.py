"""Symbol master: one row per equity symbol that has ever traded, including delisted ones.

Keeping delisted symbols avoids survivorship bias in backtests.
"""

from __future__ import annotations

import pandas as pd

from psx_ai.config import load_config


def build_symbol_master(eq: pd.DataFrame) -> pd.DataFrame:
    sectors = load_config("sectors")["sectors"]
    last_market_date = eq["date"].max()

    eq = eq.sort_values(["symbol", "date"])
    latest = eq.groupby("symbol").last()  # latest non-null values per symbol
    master = pd.DataFrame({
        "company_name": latest["company_name"],
        "sector_code": latest["sector_code"],
        "first_date": eq.groupby("symbol")["date"].min(),
        "last_date": eq.groupby("symbol")["date"].max(),
        "sessions_listed": eq.groupby("symbol").size(),
        "sessions_traded": eq.groupby("symbol")["traded"].sum(),
        "avg_volume": eq.groupby("symbol")["volume"].mean().round(0),
    })
    master["sector"] = master["sector_code"].map(sectors).fillna("Unknown")
    # Gone for more than ~1 month of sessions -> treat as delisted / suspended.
    master["is_active"] = master["last_date"] >= last_market_date - pd.Timedelta(days=30)
    return master.reset_index()
