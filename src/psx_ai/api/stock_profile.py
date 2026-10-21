"""Stock page details beyond the quote: fundamentals, performance, risk levels, plain-language
reasoning for the AI signal, peers and corporate actions.

Everything is derived from data we have. Where a figure is rule-based rather than a model
output (volatility ranges, ATR stop), the response says so.
"""

from __future__ import annotations

import math

import numpy as np
import pandas as pd

from psx_ai.knowledge.cards import describe_action, trailing_dividends

PERIODS = [("1W", 5), ("1M", 21), ("3M", 63), ("6M", 126), ("1Y", 252)]


def _f(v) -> float | None:
    if v is None or v is pd.NA:
        return None
    try:
        v = float(v)
    except (TypeError, ValueError):
        return None
    return None if math.isnan(v) or math.isinf(v) else v


def latest_eps(company: dict | None) -> tuple[float | None, str | None]:
    annual = (company or {}).get("financials", {}).get("annual") or {}
    for period, vals in annual.items():  # newest first on the PSX page
        if _f(vals.get("EPS")) is not None:
            return float(vals["EPS"]), period
    return None, None


def pe_ratio(close: float, company: dict | None) -> float | None:
    eps, _ = latest_eps(company)
    return close / eps if eps and eps > 0 else None


def performance(rows: pd.DataFrame) -> dict[str, float | None]:
    """Returns on adjusted prices (dividends and bonus included)."""
    c = rows["adj_close"].dropna().to_numpy()
    out = {label: (_f(c[-1] / c[-1 - n] - 1) if len(c) > n else None) for label, n in PERIODS}
    last = rows["date"].iloc[-1]
    prior_year = rows[rows["date"] < pd.Timestamp(year=last.year, month=1, day=1)]["adj_close"].dropna()
    out["YTD"] = _f(c[-1] / prior_year.iloc[-1] - 1) if len(prior_year) else None
    return out


def atr(rows: pd.DataFrame, n: int = 14) -> float | None:
    r = rows.dropna(subset=["high", "low", "close"]).tail(n + 1)
    if len(r) < n + 1:
        return None
    prev = r["close"].shift()
    tr = pd.concat([r["high"] - r["low"], (r["high"] - prev).abs(), (r["low"] - prev).abs()], axis=1).max(axis=1)
    return _f(tr.iloc[1:].mean())


def beta(rows: pd.DataFrame, index_values: pd.Series, sessions: int = 252) -> float | None:
    """Sensitivity of the stock's daily return to the index over the last year."""
    s = rows.set_index("date")["adj_close"].pct_change()
    m = index_values.pct_change()
    both = pd.concat([s, m], axis=1, join="inner").dropna().tail(sessions)
    if len(both) < 60 or both.iloc[:, 1].var() == 0:
        return None
    return _f(both.cov().iloc[0, 1] / both.iloc[:, 1].var())


def risk_levels(close: float, vol_20: float | None, atr_14: float | None) -> dict:
    """Volatility-based ranges and an ATR stop: rules of thumb, not price forecasts."""
    out = {"method": "rule-based (volatility / ATR), not an AI price forecast", "atr_14": atr_14}
    if vol_20:
        for h in (5, 20):
            move = close * vol_20 * math.sqrt(h)
            out[f"range_{h}"] = [close - move, close + move]
    if atr_14:
        out["stop_2atr"] = close - 2 * atr_14
    return out


def reasoning(market: pd.Series | None, pred: pd.Series | None, pe: float | None, sector_pe: float | None,
              dividend_yield: float | None) -> list[str]:
    """Plain-language facts behind the signal, from the model's own inputs."""
    notes = []
    if pred is not None and _f(pred.get("prob_5")) is not None:
        top = max(1, round((1 - pred["rank_5"]) * 100))
        lg, dl = _f(pred.get("prob_lgbm_5")), _f(pred.get("prob_dl_5"))
        agree = lg is not None and dl is not None and abs(lg - dl) < 0.05
        notes.append(
            f"AI ensemble rates it {pred['signal_5']} for the next 5 sessions: top {top}% of the 150 most "
            f"liquid stocks ({pred['prob_5'] * 100:.1f}% chance of beating the median)"
            + ("; LightGBM and LSTM agree." if agree else "; the two models differ, so the signal is weaker.")
        )
    if market is not None:
        d50, d200 = _f(market.get("dist_sma_50")), _f(market.get("dist_sma_200"))
        if d50 is not None and d200 is not None:
            trend = "uptrend" if d200 > 0 and d50 < d200 else "downtrend" if d200 < 0 and d50 > d200 else "mixed trend"
            notes.append(f"Price is {d200 * 100:+.1f}% vs its 200-day average and {d50 * 100:+.1f}% vs its 50-day average ({trend}).")
        rsi = _f(market.get("rsi_14"))
        if rsi is not None:
            zone = "overbought" if rsi >= 70 else "oversold" if rsi <= 30 else "neutral"
            notes.append(f"RSI(14) is {rsi:.0f} ({zone}).")
        r1m, r1y = _f(market.get("ret_1m")), _f(market.get("ret_1y"))
        if r1m is not None and r1y is not None:
            notes.append(f"Return: {r1m * 100:+.1f}% over 1 month, {r1y * 100:+.1f}% over 1 year (with dividends).")
    if pe is not None:
        rel = "" if sector_pe is None else (" cheaper than" if pe < sector_pe else " more expensive than") + f" the sector median of {sector_pe:.1f}"
        notes.append(f"P/E {pe:.1f}{rel}.")
    if dividend_yield:
        notes.append(f"Estimated dividend yield over the last 12 months: {dividend_yield * 100:.1f}%.")
    return notes


def corporate_actions(actions: pd.DataFrame, limit: int = 10) -> list[dict]:
    recent = actions.sort_values("date", ascending=False).head(limit)
    return [{"date": r["date"].date(), "description": describe_action(r)} for _, r in recent.iterrows()]


def dividend_yield(actions: pd.DataFrame, close: float, as_of) -> tuple[float | None, float]:
    dps = trailing_dividends(actions, as_of)
    return (dps / close if dps > 0 and close else None), dps


def sector_pe(snapshot: pd.DataFrame, sector: str, companies: dict[str, dict]) -> float | None:
    pes = [pe_ratio(r.close, companies.get(r.symbol)) for r in snapshot[snapshot["sector"] == sector].itertuples()]
    pes = [p for p in pes if p is not None and p < 200]
    return float(np.median(pes)) if len(pes) >= 3 else None


# ---------------- fundamental analysis ----------------

REVENUE_KEYS = ["Sales", "Total Income", "Mark-up Earned"]

# Ratio cards: (key, label, unit, which direction is better). P/B, ROE and ROA are not on the
# PSX company page, so margins / PEG take their place.
RATIO_CARDS = [
    ("pe", "P/E Ratio", "x", "lower"),
    ("peg", "PEG Ratio", "x", "lower"),
    ("net_margin", "Net Profit Margin", "%", "higher"),
    ("gross_margin", "Gross Profit Margin", "%", "higher"),
    ("eps_growth", "EPS Growth", "%", "higher"),
    ("dividend_yield", "Dividend Yield", "%", "higher"),
]


def _year_key(period: str) -> int:
    digits = "".join(ch for ch in period if ch.isdigit())
    return int(digits[-4:]) if len(digits) >= 4 else 0


def revenue_of(vals: dict) -> tuple[str, float | None]:
    for k in REVENUE_KEYS:
        if _f(vals.get(k)) is not None:
            return ("Revenue" if k == "Sales" else k), float(vals[k])
    return "Revenue", None


def company_ratios(close: float, company: dict | None, dividend_yield_: float | None) -> dict[str, float | None]:
    ratios = (company or {}).get("ratios") or {}
    latest = ratios[max(ratios, key=_year_key)] if ratios else {}
    return {
        "pe": pe_ratio(close, company),
        "peg": _f(latest.get("PEG")),
        "net_margin": _f(latest.get("Net Profit Margin (%)")),
        "gross_margin": _f(latest.get("Gross Profit Margin (%)")),
        "eps_growth": _f(latest.get("EPS Growth (%)")),
        "dividend_yield": None if dividend_yield_ is None else dividend_yield_ * 100,
    }


def ratio_tag(key: str, value: float | None, median: float | None) -> str | None:
    """Plain comparison with the sector median."""
    if value is None or median is None:
        return None
    if key == "pe":
        return "Below sector" if value < median else "Above sector"
    if key == "peg":
        return "Attractive" if 0 < value < 1 else "Expensive" if value > median else "Fair"
    better = value > median
    return {"net_margin": ("Above avg", "Below avg"), "gross_margin": ("Above avg", "Below avg"),
            "eps_growth": ("Strong", "Weak"), "dividend_yield": ("High", "Low")}[key][0 if better else 1]


def annual_series(company: dict | None) -> list[dict]:
    annual = (company or {}).get("financials", {}).get("annual") or {}
    out = []
    for period in sorted(annual, key=_year_key):
        label, rev = revenue_of(annual[period])
        out.append({"period": period, "revenue": rev, "revenue_label": label,
                    "net_profit": _f(annual[period].get("Profit after Taxation")), "eps": _f(annual[period].get("EPS"))})
    return out


def yoy(series: list[dict], key: str) -> tuple[float | None, float | None]:
    """Latest value and its change vs the previous year."""
    vals = [s[key] for s in series if s[key] is not None]
    if not vals:
        return None, None
    if len(vals) < 2 or vals[-2] in (0, None):
        return vals[-1], None
    return vals[-1], (vals[-1] - vals[-2]) / abs(vals[-2])
