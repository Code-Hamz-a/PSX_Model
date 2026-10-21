import numpy as np
import pandas as pd
import pytest

from psx_ai.evaluation.backtest import backtest
from psx_ai.evaluation.walk_forward import walk_forward_folds
from psx_ai.features.labels import add_labels
from psx_ai.features.technical import _per_symbol, rsi


def _series(n=300, seed=0):
    rng = np.random.default_rng(seed)
    close = 100 * np.exp(np.cumsum(rng.normal(0, 0.02, n)))
    dates = pd.bdate_range("2020-01-01", periods=n)
    return pd.DataFrame({
        "date": dates, "symbol": "AAA",
        "adj_open": close, "adj_high": close * 1.01, "adj_low": close * 0.99, "adj_close": close,
        "close": close, "volume": rng.integers(1000, 5000, n), "traded": True,
    })


def test_rsi_bounds_and_trend():
    up = pd.Series(np.arange(1, 50, dtype=float))
    assert rsi(up).iloc[-1] == pytest.approx(100)
    r = rsi(pd.Series(_series()["adj_close"]))
    assert r.dropna().between(0, 100).all()


def test_features_do_not_look_ahead():
    df = _series()
    full = _per_symbol(df)
    cut = 200
    truncated = _per_symbol(df.iloc[:cut])
    pd.testing.assert_frame_equal(full.iloc[:cut], truncated)


def test_labels_use_delayed_entry():
    df = _series(30)
    df["suspicious"] = False
    df["in_universe"] = True
    out = add_labels(df, horizons=[5], entry_delay=1)
    c = df["adj_close"]
    assert out.loc[0, "fwd_ret_5"] == pytest.approx(c[6] / c[1] - 1)
    assert out["fwd_ret_5"].iloc[-6:].isna().all()


def test_label_invalid_when_window_has_price_reset():
    df = _series(30)
    df["suspicious"] = False
    df.loc[4, "suspicious"] = True
    df["in_universe"] = True
    out = add_labels(df, horizons=[5], entry_delay=1)
    assert out.loc[0:3, "fwd_ret_5"].isna().all()  # windows covering row 4
    assert out.loc[4:, "fwd_ret_5"].iloc[:5].notna().all()


def test_walk_forward_gap_prevents_overlap():
    dates = pd.Series(pd.bdate_range("2016-01-01", "2020-12-31"))
    sessions = pd.DatetimeIndex(dates)
    for fold in walk_forward_folds(dates, 2018, gap=25):
        between = sessions[(sessions > fold.train_end) & (sessions < fold.test_start)]
        assert len(between) == 25
        assert fold.test_start.year == fold.year


def test_backtest_picks_top_and_charges_costs():
    preds = pd.DataFrame({
        "date": pd.to_datetime(["2024-01-01"] * 4),
        "symbol": list("ABCD"),
        "prob": [0.9, 0.8, 0.2, 0.1],
        "fwd_ret_5": [0.10, 0.06, -0.02, -0.04],
    })
    bt = backtest(preds, horizon=5, top_k=2, cost_per_side=0.002)
    assert bt.loc[0, "strategy"] == pytest.approx(0.08 - 0.002)
    assert bt.loc[0, "benchmark"] == pytest.approx(0.025)


def test_intraday_label_is_next_session_open_to_close():
    df = _series(30)
    df["suspicious"] = False
    df["in_universe"] = True
    df["adj_open"] = df["adj_close"] * 0.99
    df.loc[10, "traded"] = False
    out = add_labels(df, horizons=[1], entry_delay=1)
    c, o = df["adj_close"], df["adj_open"]
    assert out.loc[0, "fwd_ret_1"] == pytest.approx(c[1] / o[1] - 1)
    assert pd.isna(out.loc[9, "fwd_ret_1"])   # stock did not trade the next session


def test_intraday_backtest_charges_round_trip_every_day():
    preds = pd.DataFrame({
        "date": pd.to_datetime(["2024-01-01", "2024-01-02"]), "symbol": ["A", "A"],
        "prob": [0.9, 0.9], "fwd_ret_1": [0.01, 0.01],
    })
    bt = backtest(preds, horizon=1, top_k=1, cost_per_side=0.002)
    assert bt["strategy"].tolist() == pytest.approx([0.006, 0.006])
