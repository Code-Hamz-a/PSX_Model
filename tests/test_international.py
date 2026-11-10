import numpy as np
import pandas as pd

from psx_ai.fundamentals import international as intl

T = pd.Timestamp


def test_world_values_come_only_from_before_the_session():
    cal = pd.Series(pd.to_datetime(["2024-01-02", "2024-01-03", "2024-01-05"]))
    s = pd.DataFrame({"date": pd.to_datetime(["2024-01-01", "2024-01-02", "2024-01-04"]), "close": [1.0, 2.0, 4.0]})
    assert intl.before(cal, s, "close").tolist() == [1.0, 2.0, 4.0]  # the same-day value is never used
    assert intl.before(cal, s, "close", exact=True).tolist() == [2.0, 2.0, 4.0]


def test_monthly_values_wait_for_publication():
    m = pd.DataFrame({"month": pd.to_datetime(["2025-04-01", "2025-05-01"]), "GPR": [100.0, 200.0]})
    avail = intl.monthly_available(m, "GPR", 2)
    assert avail["date"].tolist() == [T("2025-06-01"), T("2025-07-01")]
    cal = pd.Series(pd.to_datetime(["2025-05-30", "2025-06-02", "2025-07-01"]))
    out = intl.before(cal, avail, "GPR", exact=True)
    assert np.isnan(out[0]) and out[1:].tolist() == [100.0, 200.0]


def test_rolling_beta_recovers_a_known_exposure():
    rng = np.random.default_rng(0)
    x = rng.normal(0, 0.01, 400)
    df = pd.DataFrame({"symbol": "X", "date": pd.bdate_range("2020-01-01", periods=400), "f": x,
                       "r": 2.0 * x + rng.normal(0, 0.001, 400)})
    beta = intl.rolling_beta(df, "f", "r", 250, 120)
    assert beta.iloc[:119].isna().all()
    assert abs(beta.iloc[-1] - 2.0) < 0.05


def test_gdelt_windows_end_the_day_before():
    days = pd.date_range("2024-01-01", "2024-03-31")
    tone = pd.DataFrame({"date": days, "topic": "india", "measure": "tone", "value": 0.0})
    tone.loc[tone["date"] == T("2024-03-10"), "value"] = -30.0
    rows = []
    for topic in ("security", "economy"):
        rows.append(tone.assign(topic=topic, value=0.0))
    vol = tone.assign(measure="volume", value=10.0)
    gdelt = pd.concat([tone, vol, *rows], ignore_index=True)
    cal = pd.Series(pd.to_datetime(["2024-03-10", "2024-03-11"]))
    out = intl.gdelt_states(cal, gdelt, 30, 365)
    assert out["intl_gdelt_india_tone"][0] == 0.0  # the spike on 10 March is not yet known that day
    assert out["intl_gdelt_india_tone"][1] < 0
