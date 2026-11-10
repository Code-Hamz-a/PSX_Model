import numpy as np
import pandas as pd

from psx_ai.fundamentals import banks, surprise


def test_bank_item_labels():
    assert banks.item_code("A. Total equity (A1 to A4)") == "equity"
    assert banks.item_code("3. Net markup/interest income") == "net_markup"
    assert banks.item_code("5. Net markup/interest income after provisions") is None
    assert banks.item_code("6. Advances-non-performing/classified") == "npl"
    assert banks.item_code("10. Profit/(loss) after taxation") == "pat"
    assert banks.item_code("9. Profit/(loss) before taxation") is None


def test_bank_ratios():
    y = pd.DataFrame({"symbol": "B", "year": [2023, 2024], "pat": [10.0, 15.0], "equity": [100.0, 120.0],
                      "assets": [1000.0, 1200.0], "npl": [5.0, 6.0], "gross_adv": [100.0, 120.0],
                      "provisions": [4.0, 6.0], "deposits": [800.0, 1000.0], "net_markup": [30.0, 36.0]})
    r = banks.ratios(y).set_index("year")
    assert r.loc[2024, "bank_npl"] == 0.05 and r.loc[2024, "bank_coverage"] == 1.0
    assert r.loc[2024, "bank_adr"] == 0.12 and r.loc[2024, "bank_capital"] == 0.1
    assert r.loc[2024, "bank_profit_growth"] == 0.5 and pd.isna(r.loc[2023, "bank_profit_growth"])


def test_surprise_uses_only_earlier_quarters_for_the_scale():
    n = 12
    fy = [2018 + i // 4 for i in range(n)]
    q = [i % 4 + 1 for i in range(n)]
    value = [10.0 + i for i in range(n)]  # steady growth: every year-on-year change is 4
    value[-1] += 10.0  # the last quarter jumps
    quarters = pd.DataFrame({"symbol": "X", "item": "profit", "fy": fy, "q": q, "value": value,
                             "known_date": pd.date_range("2018-05-01", periods=n, freq="91D")})
    rng = np.random.default_rng(1)
    quarters.loc[4:10, "value"] += rng.normal(0, 0.5, 7)  # some noise so the std is not zero
    s = surprise.surprises(quarters, window=8, min_quarters=4)
    assert len(s) >= 1
    last = s.sort_values("p").iloc[-1]
    assert last["p"] == 2020 * 4 + 4 and last["surprise"] > 5  # a large positive surprise
