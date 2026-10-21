"""Simple long-only backtest of model signals.

Every `horizon` sessions (non-overlapping): after the close of day t, rank the universe
by predicted probability, buy the top_k equally weighted at the close of t+1 and hold
for `horizon` sessions. Costs are charged on the traded fraction of the portfolio.

Benchmark: equal-weighted liquid universe on the same schedule, no costs.
Note: PSX has no KSE-100 total-return series in this dataset yet.
"""

from __future__ import annotations

import numpy as np
import pandas as pd


def backtest(preds: pd.DataFrame, horizon: int, top_k: int, cost_per_side: float) -> pd.DataFrame:
    fwd = f"fwd_ret_{horizon}"
    preds = preds[preds[fwd].notna()]
    dates = np.sort(preds["date"].unique())[::horizon]

    rows, held = [], set()
    for d in dates:
        day = preds[preds["date"] == d]
        picks = day.nlargest(top_k, "prob")
        new = set(picks["symbol"])
        if horizon == 1:
            # Intraday: every position is opened and closed in the same session.
            turnover, cost = 1.0, 2 * cost_per_side
        else:
            turnover = 1.0 if not held else len(new - held) / top_k
            cost = cost_per_side * turnover * (1 if not held else 2)  # buy only on first period
        rows.append({
            "date": pd.Timestamp(d),
            "strategy": picks[fwd].mean() - cost,
            "benchmark": day[fwd].mean(),
            "turnover": turnover,
        })
        held = new
    return pd.DataFrame(rows)


def performance(period_returns: pd.Series, dates: pd.Series, horizon: int) -> dict:
    equity = (1 + period_returns).cumprod()
    years = max((dates.iloc[-1] - dates.iloc[0]).days / 365.25, 1e-9)
    periods_per_year = 250 / horizon
    drawdown = equity / equity.cummax() - 1
    return {
        "total_return": equity.iloc[-1] - 1,
        "cagr": equity.iloc[-1] ** (1 / years) - 1,
        "ann_volatility": period_returns.std() * np.sqrt(periods_per_year),
        "sharpe_rf0": period_returns.mean() / period_returns.std() * np.sqrt(periods_per_year),
        "max_drawdown": drawdown.min(),
    }


def summarize(bt: pd.DataFrame, horizon: int) -> pd.DataFrame:
    strat = performance(bt["strategy"], bt["date"], horizon)
    bench = performance(bt["benchmark"], bt["date"], horizon)
    summary = pd.DataFrame({"strategy": strat, "benchmark": bench})
    summary.loc["periods_beating_benchmark"] = [(bt["strategy"] > bt["benchmark"]).mean(), np.nan]
    summary.loc["avg_turnover"] = [bt["turnover"].mean(), np.nan]
    return summary
