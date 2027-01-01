import pandas as pd
import pytest

from psx_ai.api import health
from psx_ai.config import load_config

CFG = load_config("fundamentals")["health"]
SPECS = CFG["companies"]


def _items(rows):
    base = {"cash_dividends": 0.0, "cfo": 10.0, "current_assets": 120.0, "current_liab": 100.0, "ebit": 30.0,
            "equity": 200.0, "fin_expense": 10.0, "gross_profit": 40.0, "noncurrent_liab": 50.0, "pat": 20.0,
            "sales": 100.0, "total_assets": 400.0}
    out = []
    for r in rows:
        d = {**base, **r}
        d["period_end"] = pd.Timestamp(f"{d['year']}-06-30")
        out.append(d)
    return pd.DataFrame(out)


def test_company_measures_ratios_and_growth():
    m = health.company_measures(_items([{"symbol": "A", "year": 2023}, {"symbol": "A", "year": 2024, "sales": 110.0,
                                                                         "pat": 30.0, "cash_dividends": 15.0}]), 0.4)
    last = m.iloc[-1]
    assert last["roe"] == pytest.approx(30 / 200)
    assert last["net_margin"] == pytest.approx(30 / 110)
    assert last["debt_ratio"] == pytest.approx(150 / 400)
    assert last["interest_cover"] == pytest.approx(3.0)
    assert last["current_ratio"] == pytest.approx(1.2)
    assert last["sales_growth"] == pytest.approx(0.10)
    assert last["profit_growth"] == pytest.approx(0.50)
    assert last["payout"] == pytest.approx(0.5)
    assert not last["basis_flag"]


def test_growth_not_computed_across_missing_year_and_basis_change_flagged():
    m = health.company_measures(_items([
        {"symbol": "A", "year": 2021}, {"symbol": "A", "year": 2023},  # gap: no growth
        {"symbol": "B", "year": 2023}, {"symbol": "B", "year": 2024, "sales": 30.0, "total_assets": 100.0},
    ]), 0.4)
    a = m[m["symbol"] == "A"].iloc[-1]
    b = m[m["symbol"] == "B"].iloc[-1]
    assert pd.isna(a["sales_growth"])
    assert b["basis_flag"]


def test_guards_and_ranks():
    spec = SPECS["roe"]
    assert health.status(-0.05, 0.99, spec, CFG) == "Weak"  # loss: weak whatever the rank
    assert health.status(0.20, 0.9, spec, CFG) == "Strong"
    assert health.status(0.10, 0.5, spec, CFG) == "Average"
    assert health.status(0.02, 0.1, spec, CFG) == "Weak"
    assert health.status(1.2, 0.9, SPECS["debt_ratio"], CFG) == "Weak"  # liabilities above assets
    # No finance cost: low cover must not count as weak.
    assert health.status(0.0, None, SPECS["interest_cover"], CFG, no_finance_cost=True) is None
    assert health.status(None, 0.9, spec, CFG) is None


def test_peer_group_falls_back_to_all_companies_when_sector_small():
    rows = ([{"symbol": f"C{i}", "year": 2024, "pat": float(i), "noncurrent_liab": 10.0 * i} for i in range(6)]
            + [{"symbol": "S1", "year": 2024, "pat": 50.0}])
    m = health.company_measures(_items(rows), 0.4)
    sectors = pd.Series({**{f"C{i}": "Cement" for i in range(6)}, "S1": "Sugar"})
    ranked = health.peer_ranks(m, sectors, SPECS, min_peers=5)
    cement = ranked[ranked["symbol"] == "C5"].iloc[0]
    sugar = ranked[ranked["symbol"] == "S1"].iloc[0]
    assert cement["roe_peers"] == "sector" and cement["roe_rank"] == pytest.approx(1.0)
    assert sugar["roe_peers"] == "all" and sugar["roe_rank"] == pytest.approx(1.0)
    # Lower is better for debt: the lowest debt ratio gets the top rank.
    assert ranked.loc[ranked["symbol"] == "C0", "debt_ratio_rank"].iloc[0] == pytest.approx(1.0)
    assert ranked.loc[ranked["symbol"] == "C5", "debt_ratio_rank"].iloc[0] < 0.2


def test_company_health_hides_growth_status_across_basis_change():
    rows = [{"symbol": f"C{i}", "year": y, "pat": 10.0 + i} for i in range(6) for y in (2023, 2024)]
    rows.append({"symbol": "C0", "year": 2025, "sales": 20.0, "total_assets": 100.0})
    m = health.company_measures(_items(rows), 0.4)
    ranked = health.peer_ranks(m, pd.Series({f"C{i}": "Cement" for i in range(6)}), SPECS, 5)
    out = health.company_health("C0", ranked, SPECS, CFG, "company")
    growth = {x["key"]: x for x in out["measures"] if x["group"] == "Growth"}
    assert growth["sales_growth"]["flag"] == "basis_change" and growth["sales_growth"]["status"] is None
    assert out["fiscal_year"] == 2025 and out["years_available"] == [2023, 2024, 2025]
    assert {g["group"] for g in out["groups"]} == {"Profitability", "Debt", "Liquidity", "Cash flow", "Growth", "Dividends"}
    assert health.company_health("NOPE", ranked, SPECS, CFG, "company") is None


def test_bank_measures():
    b = pd.DataFrame([{"symbol": "BK", "year": y, "assets": 1000.0, "deposits": 800.0, "equity": 80.0, "gross_adv": 400.0,
                       "net_markup": 40.0, "npl": 20.0, "pat": p, "provisions": 18.0, "period_end": pd.Timestamp(f"{y}-12-31")}
                      for y, p in ((2024, 10.0), (2025, 12.0))])
    m = health.bank_measures(b).iloc[-1]
    assert m["npl"] == pytest.approx(0.05) and m["coverage"] == pytest.approx(0.9)
    assert m["capital"] == pytest.approx(0.08) and m["adr"] == pytest.approx(0.5)
    assert m["profit_growth"] == pytest.approx(0.2)


def _groups(*statuses):
    return [{"group": f"g{i}", "status": s} for i, s in enumerate(statuses)]


def test_overall_badge_averages_groups_and_needs_enough_recent_data():
    end, today = pd.Timestamp("2025-06-30"), pd.Timestamp("2026-01-15")
    assert health.overall_status(_groups("Strong", "Strong", "Average"), end, today, CFG) == "Strong"
    assert health.overall_status(_groups("Weak", "Weak", "Average", None), end, today, CFG) == "Weak"
    assert health.overall_status(_groups("Strong", "Weak", "Average"), end, today, CFG) == "Average"
    # Too few rated groups, or a fiscal year that ended too long ago: not rated.
    assert health.overall_status(_groups("Strong", "Strong", None), end, today, CFG) is None
    assert health.overall_status(_groups("Strong", "Strong", "Strong"), end, pd.Timestamp("2027-06-30"), CFG) is None


def test_health_badges_one_row_per_company():
    weak = {"pat": -5.0, "cfo": -10.0, "current_assets": 50.0, "noncurrent_liab": 400.0}
    items = _items([{"symbol": s, "year": 2024, "pat": p} for s, p in [("A", 40.0), ("B", 20.0), ("D", 25.0),
                                                                          ("E", 30.0)]]
                   + [{"symbol": "C", "year": 2024, **weak}])
    ranked = health.peer_ranks(health.company_measures(items, 0.4), pd.Series(dtype=str), SPECS, CFG["min_peers"])
    badges = health.health_badges(ranked, SPECS, CFG, "company", pd.Timestamp("2025-01-01"))
    assert sorted(badges.index) == ["A", "B", "C", "D", "E"]
    assert set(badges["health_year"]) == {2024}
    assert badges.loc["C", "health"] == "Weak"  # loss, debt > assets, low liquidity, cash outflow


def test_filter_badge_is_point_in_time():
    from psx_ai.evaluation.health_filter_experiment import point_in_time

    badges = pd.DataFrame([
        {"symbol": "A", "year": 2020, "period_end": pd.Timestamp("2020-06-30"), "health": "Weak", "kind": "company"},
        {"symbol": "B", "year": 2020, "period_end": pd.Timestamp("2020-12-31"), "health": "Strong", "kind": "company"},
        {"symbol": "A", "year": 2021, "period_end": pd.Timestamp("2021-06-30"), "health": "Strong", "kind": "company"},
        {"symbol": "B", "year": 2021, "period_end": pd.Timestamp("2021-12-31"), "health": "Weak", "kind": "company"},
    ])
    rows = pd.DataFrame({"date": pd.to_datetime(["2021-05-01", "2021-06-15", "2022-06-15", "2023-12-01"]),
                         "symbol": ["A", "A", "A", "A"]}, index=[10, 11, 12, 13])
    got = point_in_time(rows, badges, 150, 550)
    # 2020's badges only after the year's last year end (2020-12-31) + 150 days = 2021-05-30;
    # 2021's from 2022-05-30; none once A's latest year end is more than 550 days old.
    assert got.isna().loc[10] and got.loc[11] == "Weak" and got.loc[12] == "Strong" and pd.isna(got.loc[13])
