import pandas as pd

from psx_ai.fundamentals import features as ff
from psx_ai.fundamentals import psx_pages as pp

T = pd.Timestamp


def test_period_info_uses_the_fiscal_year_end():
    # OGDC (June year-end): '2019' ends June 2019, 'Q1 2020' is July-September 2019.
    assert pp.period_info("2019", 6) == ("annual", 2019, 4, T("2019-06-30"))
    assert pp.period_info("Q1 2020", 6) == ("quarterly", 2020, 1, T("2019-09-30"))
    assert pp.period_info("Q2 2019", 12) == ("quarterly", 2019, 2, T("2019-06-30"))
    assert pp.period_info("Q3 2019", None)[3] is None
    assert pp.period_info("TTM", 6) is None


def test_result_period_from_titles():
    assert pp.result_period("Financial Results for the Quarter Ended 2024-03-31") == T("2024-03-31")
    assert pp.result_period("Financial Results for the Period ended 31st March 2023") == T("2023-03-31")
    assert pp.result_period("FINANCIAL RESULTS FOR THE HALF YEAR ENDED JUNE 30, 2023 (CONSOLIDATED)") == T("2023-06-30")
    assert pp.result_period("Transmission of Quarterly Report for the Period Ended 2023-09-31") is None  # impossible date
    assert pp.result_period("Board Meeting") is None


def _values(rows):
    return pd.DataFrame(rows, columns=["symbol", "copy", "freq", "fy", "q", "period_end", "item", "value"])


def test_known_date_prefers_the_announcement_then_the_copy():
    values = _values([
        ["X", T("2019-08-17"), "annual", 2018, 4, T("2018-06-30"), "EPS", 5.0],     # on the first copy, no announcement
        ["X", T("2019-08-17"), "annual", 2019, 4, T("2019-06-30"), "EPS", 6.0],     # first copy, but lag would end after it
        ["X", T("2019-12-11"), "quarterly", 2020, 1, T("2019-09-30"), "EPS", 1.0],  # announced 2019-10-25
        ["X", T("2020-09-20"), "quarterly", 2020, 3, T("2020-03-31"), "EPS", 2.0],  # no announcement
        ["X", T("2020-09-20"), "annual", 2018, 4, T("2018-06-30"), "EPS", 9.0],     # later restatement: ignored
    ])
    announced = pd.DataFrame({"symbol": ["X"], "period_end": [T("2019-09-30")], "announced": [T("2019-10-25")]})
    out = pp.assign_known_dates(values, announced, {"annual": 150, "quarterly": 70}).set_index(["fy", "q"])
    assert out.loc[(2018, 4), "value"] == 5.0
    assert out.loc[(2018, 4), "date_source"] == "assumed_lag"
    assert out.loc[(2018, 4), "known_date"] == T("2018-06-30") + pd.Timedelta(days=150)
    assert out.loc[(2019, 4), "known_date"] == T("2019-08-18")  # the copy proves it was public by then
    assert out.loc[(2020, 1), "known_date"] == T("2019-10-26")
    assert out.loc[(2020, 3), "known_date"] == T("2020-09-21")
    assert (out["known_date"] > out["period_end"]).all()


def test_q4_and_ttm_never_enter_before_their_last_input():
    k = [T("2019-10-01"), T("2020-01-01"), T("2020-04-01"), T("2020-09-01")]
    rows = [["X", "quarterly", 2020, q, "profit", v, k[q - 1]] for q, v in [(1, 10.0), (2, 20.0), (3, 30.0)]]
    rows.append(["X", "annual", 2020, 4, "profit", 100.0, k[3]])
    values = pd.DataFrame(rows, columns=["symbol", "freq", "fy", "q", "item", "value", "known_date"])
    q = ff.quarterly(values).set_index("q")
    assert q.loc[4, "value"] == 40.0 and q.loc[4, "known_date"] == k[3]
    t = ff.trailing(ff.quarterly(values)).set_index("p")
    last = t.loc[2020 * 4 + 3]
    assert last["ttm"] == 100.0 and last["known_date"] == k[3]
    assert pd.isna(t.loc[2020 * 4 + 2, "ttm"])  # only three quarters known then


def test_latest_by_known_date_never_steps_back_to_an_older_period():
    t = pd.DataFrame({"symbol": "X", "item": "profit", "p": [10, 11, 9], "ttm": [1.0, 2.0, 3.0], "ttm_growth": 0.0, "yoy_q": 0.0,
                      "value": 1.0, "known_date": [T("2020-01-01"), T("2020-04-01"), T("2020-05-01")]})
    out = ff.latest_by_known_date(t)
    assert out["p"].tolist() == [10, 11]


def test_as_of_merge_uses_only_known_values():
    panel = pd.DataFrame({"symbol": "X", "date": pd.to_datetime(["2023-11-24", "2023-11-27", "2023-11-28"])}).reset_index()
    res = pd.DataFrame({"symbol": "X", "known": pd.to_datetime(["2022-11-27", "2023-11-27"]), "eps": [110.14, 158.56]})
    out = ff._asof(panel, res, "known", ["eps"]).sort_values("date")
    assert out["eps"].tolist() == [110.14, 158.56, 158.56]


def test_split_factor_scales_shares_and_dividends():
    actions = pd.DataFrame({
        "symbol": "LUCK", "date": pd.to_datetime(["2025-04-28", "2025-09-17"]), "adj_ratio": [0.2, 0.99],
        "adj_event": ["unmarked", "marked"], "ex_dividend": [False, True], "ex_bonus": False, "ex_right": False,
    })
    f = ff.split_factor(actions)
    assert f["factor"].tolist() == [0.2]  # the dividend is not a split
    frame = pd.DataFrame({"symbol": "LUCK", "date": pd.to_datetime(["2025-04-25", "2025-04-28"])})
    assert ff.factor_at(frame, f, "date", "f").tolist() == [1.0, 0.2]
