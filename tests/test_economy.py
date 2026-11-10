import pandas as pd

from psx_ai.fundamentals import economy as e

T = pd.Timestamp


def test_policy_rate_and_change_from_statement_text():
    text = ("Monetary Policy Statement November 4, 2024 1. At its meeting today, the Monetary Policy Committee (MPC) "
            "decided to cut the policy rate by 250 basis points to 15 percent, effective from November 5, 2024.")
    assert e.statement_date(text, "x.pdf") == (T("2024-11-04"), "text")
    assert e.policy_rate(text) == 15.0
    assert e.rate_step(text) == -2.5


def test_rate_across_decimal_points_and_from_to():
    text = "The Central Board of Directors has decided to reduce the SBP policy rate by 50 basis points from 8.5 percent to 8.0 percent."
    assert e.policy_rate(text) == 8.0
    assert e.explicit_change(text) == -0.5


def test_decision_sentence_wins_over_earlier_mentions():
    text = ("Growth may gain traction due to the recent cut in policy rate to 9 percent last year. "
            "Given these conditions, the committee has decided to increase the policy rate by 100 bps to 7.50 percent.")
    assert e.policy_rate(text) == 7.5


def test_date_falls_back_to_the_end_of_the_file_month():
    assert e.statement_date("MONETARY POLICY STATEMENT January 2014", "MPS-Jan-2014-Eng.pdf") == (T("2014-01-31"), "file_month_end")


def test_statement_files_exclude_compendiums():
    assert e.is_statement("MPS-Jan-2014-Eng.pdf")
    assert e.is_statement("Monetary_Policy_Statement___Nov_4__2024__English_36_monetary-policy-statement.pdf")
    assert not e.is_statement("MPS-Jan-2014-Compendium.pdf")
    assert not e.is_statement("MPIC_July_2026.pdf")


def test_tone_sign():
    hawk = "upside risks to inflation; inflationary pressures remain elevated; the committee decided to raise the policy rate"
    dove = "disinflation continued; downside risks to growth; the committee decided to cut the policy rate to support growth"
    assert e.tone(hawk)[0] > 0 > e.tone(dove)[0]


def test_reserve_dates_with_footnote_marks():
    assert e._week_end("04-Feb-2113/") == T("2021-02-04")
    assert e._week_end(T("2011-05-07")) == T("2011-05-07")
    assert e._week_end("END PERIOD") is None


def test_rate_sensitivity_uses_reactions_on_the_next_session():
    dates = pd.bdate_range("2020-01-01", periods=40)
    events = pd.DataFrame({"date": dates[[2, 6, 10, 14, 18, 22, 26]], "rate_change": [1.0, -1.0, 0.5, -0.5, 2.0, -2.0, 1.0]})
    ret = pd.Series(0.0, index=dates)
    react = dates[[3, 7, 11, 15, 19, 23, 27]]
    ret[react] = 0.01 * events["rate_change"].to_numpy()  # +1% excess return per point of hike
    panel = pd.DataFrame({"symbol": "X", "date": dates, "ret_1": ret.to_numpy(), "mkt_ret_1": 0.0})
    s = e.rate_sensitivity(panel, events, n_events=20, min_events=6)
    assert s["known"].tolist() == list(react)
    assert s["sens"].iloc[:5].isna().all() and abs(s["sens"].iloc[-1] - 0.01) < 1e-12
