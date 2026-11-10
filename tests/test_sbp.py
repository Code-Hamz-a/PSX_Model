import pandas as pd

from psx_ai.fundamentals import sbp

T = pd.Timestamp


def test_clean_name_drops_legal_words_and_former_names():
    assert sbp.clean_name("Lucky Cement Limited") == sbp.clean_name("Lucky Cement Ltd.")
    assert sbp.clean_name("Archroma Pakistan Ltd. (Formerly Clariant Pakistan Ltd)") == "ARCHROMA"
    assert sbp.clean_name("Oil & Gas Development Co. Ltd.") == "OIL AND GAS DEVELOPMENT"


def _long(rows):
    """rows: (code, year, SBP item label, value) -> the long table read_all returns."""
    return pd.DataFrame([{"code": c, "name": "X", "year": y, "item": sbp.item_code(i), "value": v} for c, y, i, v in rows])


def test_item_codes_accept_old_and_new_labels():
    assert sbp.item_code("10. Profit / (loss) after tax (F8-F9)") == "pat"
    assert sbp.item_code("12. Profit / (loss) after tax (F10-F11)") == "pat"
    assert sbp.item_code("10. Profit / (loss) before taxation (F8-F9)") is None
    assert sbp.item_code("  1. Sales") == "sales"


def test_fiscal_year_shift_from_month_or_overlap():
    # SBP fiscal year 2024 = June 2024 for June companies, December 2023 for December companies.
    months = pd.Series({"J": 6.0, "D": 12.0})
    cal = pd.DataFrame({"code": ["U"] * 3, "item": "pat", "label": [2021, 2022, 2023], "value": [1.0, 2.0, 3.0]})
    fy = pd.DataFrame({"code": ["U"] * 3, "item": "pat", "label": [2022, 2023, 2024], "value": [1.0, 2.0, 3.0]})
    shift = sbp.fy_shift(fy, cal, months)
    assert shift["J"] == 0 and shift["D"] == 1
    assert shift["U"] == 1  # no month given: FY2022-24 equal calendar 2021-23


def _full(code, year, assets, sales, pat):
    base = {"Total Assets (A+B)": assets, "C. Shareholders' Equity": 50.0, "D. Non-Current Liabilities": 20.0,
            "B. Current Assets": 40.0, "E. Current Liabilities": 30.0, "1. Sales": sales, "3. Gross profit": sales / 4,
            "6. EBIT": 12.0, "7. Financial expenses": 3.0, "10. Profit / (loss) after tax": pat,
            "11. Cash dividends": 1.0, "1. Net cash flows from operating activities": 9.0, "i) Ordinary shares": 1000.0,
            "V1. Paid up value of shares": 10.0, "V2. Market price per share": 100.0, "V3. Basic earnings per share": 1.0}
    return [(code, year, k, v) for k, v in base.items()]


def test_company_years_drops_repeated_years_and_computes_shares():
    long = _long(_full("1", 2019, 100.0, 80.0, 8.0) + _full("1", 2020, 110.0, 90.0, 9.0) + _full("1", 2021, 110.0, 90.0, 9.0))
    mapping = pd.DataFrame({"code": ["1"], "symbol": ["XYZ"], "fy_month": [6.0], "accepted": [True]})
    y = sbp.company_years(long, mapping)
    assert y["year"].tolist() == [2019, 2020]  # 2021 repeats 2020 exactly
    assert y["period_end"].tolist() == [T("2019-06-30"), T("2020-06-30")]
    assert y["shares_k"].tolist() == [100.0, 100.0]


def test_known_date_uses_the_announcement_else_the_lag():
    years = pd.DataFrame({"symbol": "X", "year": [2019, 2020], "period_end": [T("2019-06-30"), T("2020-06-30")]})
    announced = pd.DataFrame({"symbol": ["X"], "period_end": [T("2020-06-30")], "announced": [T("2020-09-20")]})
    out = sbp.assign_known_dates(years, announced, 150)
    assert out["known_date"].tolist() == [T("2019-06-30") + pd.Timedelta(days=150), T("2020-09-21")]
    assert out["date_source"].tolist() == ["assumed_lag", "announcement"]


def test_growth_needs_the_previous_consecutive_year():
    y = pd.DataFrame({"symbol": "X", "year": [2018, 2019, 2021], "sales": [100.0, 120.0, 150.0], "pat": [10.0, -5.0, 5.0],
                      "gross_profit": [20.0, 30.0, 30.0], "total_assets": 200.0, "equity": [50.0, -1.0, 60.0],
                      "cfo": 5.0, "noncurrent_liab": 50.0, "current_liab": 50.0, "current_assets": 80.0,
                      "ebit": 10.0, "fin_expense": 0.0})
    r = sbp.ratios(y).set_index("year")
    assert r.loc[2019, "sbp_sales_growth"] == 0.2
    assert r.loc[2019, "sbp_profit_growth"] == -1.5
    assert pd.isna(r.loc[2021, "sbp_sales_growth"])  # 2020 missing
    assert pd.isna(r.loc[2019, "sbp_roe"])  # negative equity
    assert r["sbp_interest_cover"].isna().all()  # no financial expense
    assert r.loc[2018, "sbp_liab_assets"] == 0.5


def test_latest_known_never_steps_back():
    y = pd.DataFrame({"symbol": "X", "year": [2019, 2020, 2018],
                      "known_date": [T("2019-11-27"), T("2020-10-01"), T("2020-11-01")]})
    assert sbp.latest_known(y)["year"].tolist() == [2019, 2020]
