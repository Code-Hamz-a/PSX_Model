"""Technical, market and sector features.

Every feature on day t uses only data up to the close of day t (no look-ahead).
Prices are corporate-action adjusted, so returns are continuous across dividends/splits.
"""

from __future__ import annotations

import numpy as np
import pandas as pd


def rsi(close: pd.Series, period: int = 14) -> pd.Series:
    """Wilder's RSI for a single symbol."""
    delta = close.diff()
    gain = delta.clip(lower=0).ewm(alpha=1 / period, adjust=False, min_periods=period).mean()
    loss = (-delta.clip(upper=0)).ewm(alpha=1 / period, adjust=False, min_periods=period).mean()
    rs = gain / loss
    return 100 - 100 / (1 + rs)


def _per_symbol(df: pd.DataFrame) -> pd.DataFrame:
    """Features for one symbol's time series (sorted by date)."""
    c, h, lo, o = df["adj_close"], df["adj_high"], df["adj_low"], df["adj_open"]
    vol = df["volume"]
    ret1 = np.log(c).diff()
    out = pd.DataFrame(index=df.index)

    for n in (1, 5, 10, 20, 60, 120):
        out[f"ret_{n}"] = np.log(c / c.shift(n))
    for n in (10, 20, 60):
        out[f"vol_{n}"] = ret1.rolling(n).std()
    out["vol_ratio_10_60"] = out["vol_10"] / out["vol_60"]

    for n in (10, 20, 50, 200):
        out[f"dist_sma_{n}"] = c / c.rolling(n).mean() - 1
    out["sma_20_50"] = c.rolling(20).mean() / c.rolling(50).mean() - 1

    out["rsi_14"] = rsi(c, 14)
    ema12, ema26 = c.ewm(span=12, adjust=False).mean(), c.ewm(span=26, adjust=False).mean()
    macd = ema12 - ema26
    out["macd_hist"] = (macd - macd.ewm(span=9, adjust=False).mean()) / c

    sma20, sd20 = c.rolling(20).mean(), c.rolling(20).std()
    out["bb_pctb"] = (c - (sma20 - 2 * sd20)) / (4 * sd20)

    true_range = pd.concat([h - lo, (h - c.shift()).abs(), (lo - c.shift()).abs()], axis=1).max(axis=1)
    out["atr_14"] = true_range.rolling(14).mean() / c
    out["range_1"] = (h - lo) / c
    out["body_1"] = (c - o) / o

    hi252, lo252 = c.rolling(252, min_periods=120).max(), c.rolling(252, min_periods=120).min()
    out["pos_52w"] = (c - lo252) / (hi252 - lo252)
    out["dist_52w_high"] = c / hi252 - 1

    log_vol = np.log1p(vol)
    out["volume_ratio_5_20"] = log_vol.rolling(5).mean() - log_vol.rolling(20).mean()
    out["volume_ratio_1_20"] = log_vol - log_vol.rolling(20).mean()
    out["log_traded_value_20"] = np.log1p((df["close"] * vol).rolling(20).mean())
    out["trade_ratio_20"] = df["traded"].astype(float).rolling(20).mean()
    return out


def add_technical_features(panel: pd.DataFrame) -> pd.DataFrame:
    feats = panel.groupby("symbol", sort=False, group_keys=False)[panel.columns].apply(_per_symbol)
    return pd.concat([panel, feats], axis=1)


def add_market_features(panel: pd.DataFrame) -> pd.DataFrame:
    """Market-wide and sector-relative features, computed over the liquid universe."""
    panel = panel.copy()
    uni = panel[panel["in_universe"]]

    by_date = uni.groupby("date")
    market = pd.DataFrame({
        "mkt_ret_1": by_date["ret_1"].mean(),
        "mkt_ret_5": by_date["ret_5"].mean(),
        "mkt_ret_20": by_date["ret_20"].mean(),
        "mkt_vol_20": by_date["vol_20"].mean(),
        "mkt_breadth_50": by_date["dist_sma_50"].apply(lambda s: (s > 0).mean()),
    })
    panel = panel.merge(market, left_on="date", right_index=True, how="left")
    panel["rel_ret_5"] = panel["ret_5"] - panel["mkt_ret_5"]
    panel["rel_ret_20"] = panel["ret_20"] - panel["mkt_ret_20"]

    sector = uni.groupby(["date", "sector_code"])["ret_20"].mean().rename("sector_ret_20")
    panel = panel.merge(sector, left_on=["date", "sector_code"], right_index=True, how="left")
    panel["sector_rel_ret_20"] = panel["ret_20"] - panel["sector_ret_20"]

    # Cross-sectional ranks are stable across bull/bear regimes.
    for col in ["ret_5", "ret_20", "ret_60", "vol_20", "rsi_14", "log_traded_value_20"]:
        panel[f"rank_{col}"] = panel[col].where(panel["in_universe"]).groupby(panel["date"]).rank(pct=True)

    panel["day_of_week"] = panel["date"].dt.dayofweek
    return panel


FEATURE_COLUMNS = [
    "ret_1", "ret_5", "ret_10", "ret_20", "ret_60", "ret_120",
    "vol_10", "vol_20", "vol_60", "vol_ratio_10_60",
    "dist_sma_10", "dist_sma_20", "dist_sma_50", "dist_sma_200", "sma_20_50",
    "rsi_14", "macd_hist", "bb_pctb", "atr_14", "range_1", "body_1",
    "pos_52w", "dist_52w_high",
    "volume_ratio_5_20", "volume_ratio_1_20", "log_traded_value_20", "trade_ratio_20",
    "mkt_ret_1", "mkt_ret_5", "mkt_ret_20", "mkt_vol_20", "mkt_breadth_50",
    "rel_ret_5", "rel_ret_20", "sector_ret_20", "sector_rel_ret_20",
    "rank_ret_5", "rank_ret_20", "rank_ret_60", "rank_vol_20", "rank_rsi_14",
    "rank_log_traded_value_20",
    "day_of_week",
]
# sector_code as a raw categorical overfit in walk-forward tests (AUC 0.553 with vs 0.556
# without); sector information enters through sector_ret_20 / sector_rel_ret_20 instead.
CATEGORICAL_FEATURES: list[str] = []
