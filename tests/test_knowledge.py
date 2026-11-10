from datetime import date
from pathlib import Path

import pandas as pd
import pytest

from psx_ai.knowledge.cards import describe_action, render_card, trailing_dividends
from psx_ai.knowledge.psx_company import parse_company_page, parse_number

FIXTURE = Path(__file__).parent / "fixtures" / "psx_company_OGDC.html"


@pytest.fixture(scope="module")
def ogdc():
    return parse_company_page(FIXTURE.read_text(encoding="utf-8"))


@pytest.mark.parametrize("raw, value", [
    ("1,290,321,529.28", 1290321529.28), ("(18.71)", -18.71), ("15.00%", 15.0),
    ("<span>56.35</span>", 56.35), ("", None), ("-", None),
])
def test_parse_number(raw, value):
    assert parse_number(raw) == value


def test_profile(ogdc):
    p = ogdc["profile"]
    assert p["description"].startswith("Oil and Gas Development Company Limited")
    assert {"name": "Ahmed Hayat Lak", "role": "CEO"} in p["key_people"]
    assert p["address"].startswith("OGDCL House")  # not swallowed by the KEY PEOPLE table
    assert p["website"] == "www.ogdcl.com"
    assert p["fiscal_year_end"] == "June"


def test_equity_financials_ratios(ogdc):
    assert ogdc["equity"] == {"market_cap_thousands": 1290321529.28, "shares": 4300928400.0,
                              "free_float_shares": 645139260.0, "free_float_pct": 15.0}
    assert ogdc["financials"]["annual"]["2026"]["EPS"] == 56.35
    assert ogdc["financials"]["quarterly"]["Q3 2026"]["Profit after Taxation"] == 42243957.0
    assert ogdc["ratios"]["2025"]["EPS Growth (%)"] == -18.71


def test_announcements(ogdc):
    cats = {a["category"] for a in ogdc["announcements"]}
    assert cats == {"Financial Results", "Board Meetings", "Others"}
    first = ogdc["announcements"][0]
    assert first["date"] == "Sep 25, 2026" and first["pdf_url"].endswith(".pdf")


def _actions(rows):
    cols = ["date", "prev_close", "ldcp", "adj_ratio", "adj_event", "ex_dividend", "ex_bonus", "ex_right"]
    df = pd.DataFrame(rows, columns=cols)
    df["date"] = pd.to_datetime(df["date"])
    return df


def test_describe_actions_and_dividend_yield():
    acts = _actions([
        ("2026-10-08", 315.91, 309.91, 0.981, "marked", True, False, False),
        ("2026-03-01", 100.0, 50.0, 0.5, "marked", False, True, False),
        ("2025-01-01", 200.0, 190.0, 0.95, "marked", True, False, False),  # older than 12 months
        ("2024-12-15", 726.6, 363.3, 0.5, "unmarked", False, False, False),
    ])
    assert describe_action(acts.iloc[0]) == "cash dividend of about Rs 6.00 per share"
    assert describe_action(acts.iloc[1]) == "bonus shares of about 100%"
    assert describe_action(acts.iloc[3]).startswith("stock split")
    assert trailing_dividends(acts, date(2026, 10, 19)) == pytest.approx(6.0)


def test_card_contents(ogdc):
    market = pd.Series({"company_name": "Oil & Gas Dev", "sector": "Oil & Gas Exploration Companies",
                        "close": 299.47, "change_pct": 0.0012, "ret_1w": -0.003, "traded_value_20": 4.8e8})
    pred = pd.Series({"prob_5": 0.579, "prob_lgbm_5": 0.562, "prob_dl_5": 0.597, "rank_5": 0.86,
                      "signal_5": "BUY", "source": "test"})
    card = render_card("OGDC", date(2026, 10, 19), {**ogdc, "fetched_on": "2026-10-20"}, market, pred,
                       _actions([("2026-10-08", 315.91, 309.91, 0.981, "marked", True, False, False)]))
    for text in ["# OGDC: Oil & Gas Dev", "## Business", "P/E: 5.3", "Dividend yield", "cash dividend",
                 "BUY - 57.9%", "Model B 59.7%", "## Recent PSX announcements", "not investment advice"]:
        assert text in card, text
    # Announcements newest first across categories.
    ann = card.split("## Recent PSX announcements")[1]
    assert ann.index("Oct 16, 2026") < ann.index("Sep 25, 2026")


def test_card_without_signal_or_profile():
    card = render_card("XYZ", date(2026, 10, 19), None,
                       pd.Series({"company_name": "XYZ Ltd", "sector": "Textile", "close": 10.0}), None,
                       _actions([]))
    assert "No AI signal" in card and "## Business" not in card


def test_fundamental_helpers():
    from psx_ai.api import stock_profile as sp

    series = sp.annual_series({"financials": {"annual": {
        "2025": {"Total Income": 120.0, "Profit after Taxation": 30.0, "EPS": 3.0},
        "2024": {"Total Income": 100.0, "Profit after Taxation": 20.0, "EPS": 2.0},
    }}})
    assert [s["period"] for s in series] == ["2024", "2025"]          # oldest first for charts
    assert series[-1]["revenue_label"] == "Total Income"              # banks: no "Sales"
    assert sp.yoy(series, "net_profit") == (30.0, pytest.approx(0.5))
    assert sp.ratio_tag("pe", 5.0, 7.0) == "Below sector"
    assert sp.ratio_tag("dividend_yield", 9.0, 6.0) == "High"
    assert sp.ratio_tag("peg", 0.5, 1.2) == "Attractive"
    assert sp.ratio_tag("net_margin", None, 10.0) is None


def test_pivots_and_trade_setup():
    from psx_ai.api.trading import pivot_points, trade_setup

    piv = pivot_points(high=110.0, low=90.0, close=100.0)
    assert piv["pivot"] == pytest.approx(100.0)
    assert (piv["r1"], piv["s1"], piv["r2"], piv["s2"]) == pytest.approx((110.0, 90.0, 120.0, 80.0))
    s = trade_setup(100.0, piv, atr_14=4.0)
    assert (s["stop_loss"], s["take_profit_1"], s["take_profit_2"]) == pytest.approx((90.0, 110.0, 120.0))
    assert s["risk_reward"] == pytest.approx(1.0)
    # Close above R1: targets fall back to ATR multiples above the entry.
    s2 = trade_setup(115.0, piv, atr_14=4.0)
    assert s2["take_profit_1"] == pytest.approx(119.0) and s2["take_profit_1"] > 115.0
