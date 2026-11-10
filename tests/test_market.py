import numpy as np
import pandas as pd

from psx_ai.fundamentals import market


def test_forward_return_enters_one_session_after_the_signal():
    level = pd.Series([100.0, 110.0, 121.0, 133.1, 146.41])
    fwd = market.forward_return(level, 2)
    assert np.isclose(fwd.iloc[0], 133.1 / 110.0 - 1)  # buy at t+1, sell at t+1+h
    assert fwd.iloc[2:].isna().all()


def test_price_features_use_only_the_past():
    level = pd.Series(np.linspace(100, 200, 300), index=pd.bdate_range("2020-01-01", periods=300))
    a = market.price_features(level, "m_")
    changed = level.copy()
    changed.iloc[250:] = 1.0  # change the future only
    b = market.price_features(changed, "m_")
    pd.testing.assert_frame_equal(a.iloc[:250], b.iloc[:250])


def test_summary_of_period_returns():
    s = market.summary(pd.Series([0.1, -0.5, 0.2]), h=63)
    assert np.isclose(s["max_drawdown"], -0.5)
    years = 3 * 63 / 252
    assert np.isclose(s["cagr"], (1.1 * 0.5 * 1.2) ** (1 / years) - 1)


def test_gate_needs_all_three_checks():
    bt = {"A": {"cagr": 0.10, "max_drawdown": -0.20}, "B": {"cagr": 0.12, "max_drawdown": -0.22}}
    gate = {"min_auc_gain": 0.02, "min_years_better": 6}
    assert all(market.gate_checks(0.03, 6, bt, gate).values())
    assert not all(market.gate_checks(0.01, 6, bt, gate).values())
    bt["B"]["max_drawdown"] = -0.30
    assert not all(market.gate_checks(0.03, 7, bt, gate).values())
