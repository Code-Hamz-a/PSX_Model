"""Derived market views for the dashboard: per-stock snapshot, sectors, breadth.

Pure functions over the pipeline outputs so they can be unit-tested without the API.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

# Sessions back for each return column (adjusted prices, so dividends/splits don't distort).
RETURN_WINDOWS = {"ret_1w": 5, "ret_1m": 21, "ret_3m": 63, "ret_6m": 126, "ret_1y": 252}

# Funds distribute income too, but the dividends page is about companies.
NON_COMPANY_SECTORS = {"Exchange Traded Funds", "Close-End Mutual Fund"}
DIVIDEND_COLUMNS = [
    "symbol", "company_name", "sector", "close", "change_pct", "ret_1y", "traded_value_20", "market_cap",
    "dps_ttm", "payments_ttm", "yield_ttm", "avg_yield_5y", "years_paid_5y", "last_ex_date", "last_dps", "signals",
]


def build_snapshot(
    eod: pd.DataFrame,
    symbols: pd.DataFrame,
    latest_features: pd.DataFrame,
    predictions: pd.DataFrame,
) -> pd.DataFrame:
    """One row per active symbol as of the latest session."""
    last = eod["date"].max()
    active = symbols.loc[symbols["is_active"], ["symbol", "company_name", "sector"]]

    # Wide price/volume tables over enough history for 1-year and year-to-date returns.
    sessions = np.sort(eod["date"].unique())
    start = min(pd.Timestamp(sessions[max(0, len(sessions) - 260)]),
                pd.Timestamp(year=last.year - 1, month=12, day=1))
    window = eod[(eod["date"] >= start) & eod["symbol"].isin(active["symbol"])]
    close = window.pivot(index="date", columns="symbol", values="adj_close").ffill()
    value = (window["close"] * window["volume"]).groupby([window["date"], window["symbol"]]).sum().unstack()
    value = value.reindex(close.index).fillna(0.0)

    snap = active.set_index("symbol")
    # Columns are always present; NaN when there is not enough history.
    for col, n in RETURN_WINDOWS.items():
        snap[col] = close.iloc[-1] / close.iloc[-1 - n] - 1 if len(close) > n else np.nan
    year_start = close[close.index < pd.Timestamp(year=last.year, month=1, day=1)]
    snap["ret_ytd"] = close.iloc[-1] / year_start.iloc[-1] - 1 if len(year_start) else np.nan
    snap["traded_value_20"] = value.tail(20).mean()

    today = eod[eod["date"] == last].set_index("symbol")
    snap["close"] = today["close"]
    snap["volume"] = today["volume"]
    snap["change_pct"] = (today["close"] / today["ldcp"] - 1).where(today["traded"])
    snap["traded_value"] = today["close"] * today["volume"]

    feats = latest_features[latest_features["date"] == last]
    for col in ["rsi_14", "dist_sma_50", "dist_sma_200", "pos_52w", "vol_20"]:
        snap[col] = feats[col]

    preds = predictions.set_index("symbol")
    for col in [c for c in preds.columns if c.startswith(("prob_", "signal_"))]:
        snap[col] = preds[col]

    snap = snap[snap["close"].notna()]
    snap["volume"] = snap["volume"].fillna(0).astype(int)
    return snap.reset_index()


def _median(group: pd.DataFrame, col: str) -> float | None:
    v = group[col].median()
    return None if pd.isna(v) else float(v)


def _market_cap(group: pd.DataFrame, shares: dict[str, float]) -> float | None:
    """Sum of shares x close over the members whose share count is known (PSX company pages)."""
    caps = [shares[s] * c for s, c in zip(group["symbol"], group["close"]) if shares.get(s)]
    return float(sum(caps)) if caps else None


def sector_performance(snapshot: pd.DataFrame, shares: dict[str, float] | None = None) -> pd.DataFrame:
    """Per-sector median stock return (plus market cap where share counts are known).

    Median rather than traded-value weighting: in a speculative rally a stock's traded value
    balloons with its price, so one stock (e.g. DSIL, +139% in a month) would dominate its
    sector. Market cap is shown for size only (share counts come from the knowledge base).
    """
    rows = []
    for sector, g in snapshot[snapshot["traded_value_20"] > 0].groupby("sector"):
        traded = g.dropna(subset=["change_pct"])
        best = traded.loc[traded["change_pct"].idxmax()] if len(traded) else None
        worst = traded.loc[traded["change_pct"].idxmin()] if len(traded) else None
        rows.append({
            "sector": sector,
            "stocks": len(g),
            "advancers": int((traded["change_pct"] > 0).sum()),
            "decliners": int((traded["change_pct"] < 0).sum()),
            "traded_value": float(g["traded_value"].fillna(0).sum()),
            **{c: _median(g, c) for c in ["change_pct", "ret_1w", "ret_1m", "ret_3m", "ret_6m", "ret_1y", "ret_ytd"]},
            "market_cap": _market_cap(g, shares or {}),
            "best_symbol": None if best is None else best["symbol"],
            "best_change": None if best is None else float(best["change_pct"]),
            "worst_symbol": None if worst is None else worst["symbol"],
            "worst_change": None if worst is None else float(worst["change_pct"]),
        })
    return pd.DataFrame(rows).sort_values("traded_value", ascending=False).reset_index(drop=True)


def dividend_table(
    snapshot: pd.DataFrame,
    actions: pd.DataFrame,
    predictions: pd.DataFrame,
    as_of: pd.Timestamp,
    shares: dict[str, float] | None = None,
) -> pd.DataFrame:
    """Dividend payers of the last 12 months with their record and AI signals, top yield first.

    Amounts are estimated from PSX's price adjustment on the ex-date (prev_close - ldcp), so an
    ex-date that also has a bonus or right issue gets no amount: its cash part cannot be separated.
    The 5-year average adds each payment's yield at the time, so bonus shares and splits do not
    distort it, and shows when a high current yield comes from one special payment.
    """
    if actions.empty:
        return pd.DataFrame(columns=DIVIDEND_COLUMNS)
    payments = actions[actions["ex_dividend"] & actions["adj_event"].eq("marked")
                       & (actions["date"] > as_of - pd.Timedelta(days=5 * 365))]
    cash = payments[~payments["ex_bonus"] & ~payments["ex_right"] & (payments["prev_close"] > payments["ldcp"])]
    cash = cash.assign(dps=cash["prev_close"] - cash["ldcp"]).sort_values("date")
    recent = cash[cash["date"] > as_of - pd.Timedelta(days=365)]

    # A split, bonus or right after a payment changes the per-share basis: DLL's Rs 14 before its
    # 10-for-1 split is Rs 1.40 on today's shares, and must be compared with today's price as such.
    non_cash = actions[actions["ex_bonus"] | actions["ex_right"] | actions["adj_event"].isin(["unmarked", "consolidation"])]
    later_events = dict(tuple(non_cash[non_cash["symbol"].isin(recent["symbol"])].groupby("symbol")))

    def on_todays_shares(symbol: str, payments_: pd.DataFrame) -> pd.Series:
        later = later_events.get(symbol)
        if later is None:
            return payments_["dps"]
        factors = [later.loc[later["date"] > d, "adj_ratio"].prod() for d in payments_["date"]]
        return payments_["dps"] * factors

    is_company = ~snapshot["sector"].isin(NON_COMPANY_SECTORS) & ~snapshot["company_name"].fillna("").str.contains("(PR)", regex=False)
    companies = snapshot[(snapshot["traded_value_20"] > 0) & is_company]
    preds = predictions.set_index("symbol")
    horizons = sorted(int(c[6:]) for c in preds.columns if c.startswith("score_"))
    rows = []
    for m in companies[companies["symbol"].isin(recent["symbol"]) & (companies["close"] > 0)].itertuples():
        mine = recent[recent["symbol"] == m.symbol]
        amounts = on_todays_shares(m.symbol, mine)
        history = cash[cash["symbol"] == m.symbol]
        years_ago = (as_of - payments.loc[payments["symbol"] == m.symbol, "date"]).dt.days // 365
        share_count = (shares or {}).get(m.symbol)
        signals = {}
        if m.symbol in preds.index:
            p = preds.loc[m.symbol]
            signals = {str(h): {"score": float(p[f"score_{h}"]), "label": p[f"label_{h}"]}
                       for h in horizons if pd.notna(p[f"score_{h}"])}
        rows.append({
            "symbol": m.symbol, "company_name": m.company_name, "sector": m.sector, "close": float(m.close),
            "change_pct": m.change_pct, "ret_1y": m.ret_1y, "traded_value_20": float(m.traded_value_20),
            "market_cap": float(share_count * m.close) if share_count else None,
            "dps_ttm": float(amounts.sum()), "payments_ttm": len(mine),
            "yield_ttm": float(amounts.sum() / m.close),
            "avg_yield_5y": float((history["dps"] / history["prev_close"]).sum() / 5),
            "years_paid_5y": int(years_ago[years_ago < 5].nunique()),
            "last_ex_date": mine["date"].iloc[-1].date(), "last_dps": float(amounts.iloc[-1]),
            "signals": signals,
        })
    if not rows:
        return pd.DataFrame(columns=DIVIDEND_COLUMNS)
    return pd.DataFrame(rows, columns=DIVIDEND_COLUMNS).sort_values("yield_ttm", ascending=False).reset_index(drop=True)


def breadth_history(eod: pd.DataFrame) -> pd.DataFrame:
    """Advancing / declining stocks and traded value per session."""
    traded = eod[eod["traded"] & eod["ldcp"].gt(0)]
    change = traded["close"] / traded["ldcp"] - 1
    out = pd.DataFrame({
        "advancers": (change > 0).groupby(traded["date"]).sum(),
        "decliners": (change < 0).groupby(traded["date"]).sum(),
        "traded_value": (traded["close"] * traded["volume"]).groupby(traded["date"]).sum(),
    })
    return out.astype({"advancers": int, "decliners": int}).reset_index()


def sector_trends(eod: pd.DataFrame, snapshot: pd.DataFrame, sessions: int = 30) -> dict[str, list[float]]:
    """Recent path of each sector: cumulative median daily return of its traded members,
    starting at 100 (for small trend lines)."""
    members = snapshot[snapshot["traded_value_20"] > 0][["symbol", "sector"]]
    dates = np.sort(eod["date"].unique())[-(sessions + 1):]
    window = eod[eod["date"].isin(dates) & eod["symbol"].isin(members["symbol"])]
    close = window.pivot(index="date", columns="symbol", values="adj_close").ffill()
    daily = close.pct_change().iloc[1:]
    sector_of = members.set_index("symbol")["sector"]
    out = {}
    for sector, cols in sector_of.groupby(sector_of).groups.items():
        med = daily[[c for c in cols if c in daily]].median(axis=1).fillna(0)
        out[sector] = [round(v, 2) for v in (100 * (1 + med).cumprod()).tolist()]
    return out
