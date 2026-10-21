"""Next-session trade setup from daily data.

PSX intraday (minute) data is not available to this project, so the "intraday" view works
on the next session as a whole: classic floor-trader pivot points from the last session's
high / low / close, ATR-based risk, and the next-session (open-to-close) model signal.
"""

from __future__ import annotations

import pandas as pd

from psx_ai.api.stock_profile import _f, atr


def pivot_points(high: float, low: float, close: float) -> dict[str, float]:
    """Classic (floor) pivots: P = (H + L + C) / 3, R1 = 2P - L, S1 = 2P - H, ..."""
    p = (high + low + close) / 3
    rng = high - low
    return {"pivot": p, "r1": 2 * p - low, "s1": 2 * p - high, "r2": p + rng, "s2": p - rng,
            "r3": high + 2 * (p - low), "s3": low - 2 * (high - p)}


def trade_setup(close: float, piv: dict[str, float], atr_14: float | None) -> dict:
    """Long setup: entry at the last close, stop below support, targets at resistance.

    Rules of thumb, not forecasts. If a pivot level is on the wrong side of the entry,
    an ATR-based level is used instead.
    """
    a = atr_14 or 0.0
    stop = piv["s1"] if piv["s1"] < close else close - a
    tp1 = piv["r1"] if piv["r1"] > close else close + a
    tp2 = max(piv["r2"], tp1 + a / 2) if piv["r2"] > close else close + 2 * a
    risk = close - stop
    return {
        "entry": close, "stop_loss": stop, "take_profit_1": tp1, "take_profit_2": tp2,
        "risk_reward": (tp1 - close) / risk if risk > 0 else None,
        "method": "pivot points from the last session, ATR fallback; rules of thumb, not AI forecasts",
    }


def typical_session_range(rows: pd.DataFrame, n: int = 20) -> float | None:
    """Median (high - low) / close over recent traded sessions."""
    r = rows.dropna(subset=["high", "low", "close"]).tail(n)
    if r.empty:
        return None
    return _f(((r["high"] - r["low"]) / r["close"]).median())


def setup_for(rows: pd.DataFrame, pred: pd.Series | None) -> dict:
    last = rows.dropna(subset=["high", "low", "close"]).iloc[-1]
    close = float(last["close"])
    piv = pivot_points(float(last["high"]), float(last["low"]), close)
    atr_14 = atr(rows)
    rng = typical_session_range(rows)
    signal = None
    if pred is not None and _f(pred.get("prob_1")) is not None:
        exp = _f(pred.get("exp_return_1"))
        signal = {
            "prob": _f(pred["prob_1"]), "score": _f(pred.get("score_1")), "label": pred.get("label_1"),
            "signal": pred.get("signal_1"), "expected_return": exp, "hit_rate": _f(pred.get("exp_hit_1")),
        }
    return {
        "date": last["date"].date(), "open": _f(last["open"]), "high": float(last["high"]),
        "low": float(last["low"]), "close": close, "volume": int(last["volume"]),
        "pivots": piv, "atr_14": atr_14, "setup": trade_setup(close, piv, atr_14),
        "typical_range_pct": rng,
        "expected_range": [close * (1 - rng / 2), close * (1 + rng / 2)] if rng else None,
        "signal": signal,
    }
