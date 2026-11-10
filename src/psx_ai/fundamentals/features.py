"""Daily point-in-time fundamental features for every symbol and session.

Per-share figures on PSX pages are sometimes restated after splits, so valuation uses company
totals: profit after tax and revenue divided by market capitalisation (close x shares). Shares
come from the latest archived copy, carried across later splits, bonus and right issues with the
corporate-action factors; before a company's first copy, the first known count is carried back
the same way.

Quarterly values on PSX pages are single quarters (Q1-Q3); Q4 is the annual figure minus Q1-Q3.
Trailing-twelve-month (TTM) values need four consecutive quarters.

Every value enters a row only from its known_date (see psx_pages), through an as-of merge.

Output: data/processed/fundamental_features.parquet (symbol, date, fund_* columns).
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from psx_ai.config import data_path, load_config
from psx_ai.features.build import FEATURES_FILE
from psx_ai.fundamentals.psx_pages import SHARES_FILE, VALUES_FILE
from psx_ai.logging_utils import get_logger

log = get_logger(__name__)

OUTPUT_FILE = "fundamental_features.parquet"
RANKED = ["fund_ey_ttm", "fund_sales_yield_ttm", "fund_margin_ttm", "fund_profit_growth_ttm",
          "fund_sales_growth_ttm", "fund_profit_yoy_q", "fund_dividend_yield"]
MODEL_FEATURES = [f"{c}_rank" for c in RANKED] + ["fund_ey_ttm_sector_rank", "fund_loss", "fund_days_since_result"]


def _growth(new: pd.Series, old: pd.Series) -> pd.Series:
    """Relative change that stays meaningful when the base is negative."""
    return ((new - old) / old.abs()).where(old.abs() > 0)


def standard_items(values: pd.DataFrame, revenue_items: list[str], profit_item: str) -> pd.DataFrame:
    """Keep profit and one revenue line per company and period, named 'profit' and 'revenue'."""
    profit = values[values["item"].eq(profit_item)].assign(item="profit")
    rev = values[values["item"].isin(revenue_items)].copy()
    rev["order"] = rev["item"].map({name: i for i, name in enumerate(revenue_items)})
    rev = rev.sort_values("order").drop_duplicates(["symbol", "freq", "fy", "q"]).drop(columns="order").assign(item="revenue")
    return pd.concat([profit, rev], ignore_index=True)


def quarterly(values: pd.DataFrame) -> pd.DataFrame:
    """Single-quarter values, adding Q4 = annual - (Q1 + Q2 + Q3) when all three are known."""
    q = values[values["freq"].eq("quarterly")][["symbol", "item", "fy", "q", "value", "known_date"]]
    annual = values[values["freq"].eq("annual")][["symbol", "item", "fy", "value", "known_date"]]
    first3 = q.groupby(["symbol", "item", "fy"]).agg(n=("q", "nunique"), total=("value", "sum"), known=("known_date", "max")).reset_index()
    q4 = annual.merge(first3[first3["n"].eq(3)], on=["symbol", "item", "fy"])
    q4 = q4.assign(q=4, value=q4["value"] - q4["total"], known_date=q4[["known_date", "known"]].max(axis=1))
    return pd.concat([q, q4[["symbol", "item", "fy", "q", "value", "known_date"]]], ignore_index=True)


def trailing(quarters: pd.DataFrame) -> pd.DataFrame:
    """TTM, TTM growth and same-quarter growth for each symbol, item and quarter.

    known_date of a row is the latest known_date of every quarter it uses, so nothing enters early.
    """
    rows = []
    for (symbol, item), g in quarters.groupby(["symbol", "item"]):
        g = g.assign(p=g["fy"] * 4 + g["q"] - 1).drop_duplicates("p").set_index("p").sort_index()
        idx = range(g.index.min(), g.index.max() + 1)
        value = g["value"].reindex(idx)
        known_dates = pd.to_datetime(g["known_date"]).reindex(idx)
        known = pd.Series(known_dates.to_numpy().astype("datetime64[ns]").astype("int64"), index=idx, dtype="float64")
        known = known.where(known_dates.notna() & value.notna())
        ttm = value.rolling(4, min_periods=4).sum()
        out = pd.DataFrame({
            "symbol": symbol, "item": item, "p": list(idx), "value": value.to_numpy(), "ttm": ttm.to_numpy(),
            "ttm_growth": _growth(ttm, ttm.shift(4)).to_numpy(),
            "yoy_q": _growth(value, value.shift(4)).to_numpy(),
            "known_ns": known.rolling(8, min_periods=1).max().to_numpy(),
        })
        rows.append(out[value.notna().to_numpy()])
    t = pd.concat(rows, ignore_index=True)
    t["known_date"] = pd.to_datetime(t["known_ns"].astype("int64"))
    return t.drop(columns="known_ns")


def annual_rows(values: pd.DataFrame) -> pd.DataFrame:
    """Annual figures as trailing-twelve-month rows at the fiscal year's last quarter.

    They give coverage where four consecutive quarters are not available (mostly before 2019).
    """
    a = values[values["freq"].eq("annual")][["symbol", "item", "fy", "value", "known_date"]].sort_values("fy")
    a = a.drop_duplicates(["symbol", "item", "fy"])
    prev = a.assign(fy=a["fy"] + 1).rename(columns={"value": "prev", "known_date": "prev_known"})
    a = a.merge(prev, on=["symbol", "item", "fy"], how="left")
    return pd.DataFrame({
        "symbol": a["symbol"], "item": a["item"], "p": a["fy"] * 4 + 3, "value": a["value"], "ttm": a["value"],
        "ttm_growth": _growth(a["value"], a["prev"]), "yoy_q": float("nan"),
        "known_date": a[["known_date", "prev_known"]].max(axis=1),
    })


def latest_by_known_date(t: pd.DataFrame) -> pd.DataFrame:
    """One row per symbol and known_date, never stepping back to an older period."""
    wide = t.pivot_table(index=["symbol", "p"], columns="item", values=["ttm", "ttm_growth", "yoy_q"], aggfunc="first")
    wide.columns = [f"{a}_{b}" for a, b in wide.columns]
    known = t.groupby(["symbol", "p"])["known_date"].max()
    wide = wide.join(known).reset_index().sort_values(["symbol", "known_date", "p"])
    wide = wide[wide["p"].eq(wide.groupby("symbol")["p"].cummax())]
    return wide.drop_duplicates(["symbol", "known_date"], keep="last")


def split_factor(actions: pd.DataFrame) -> pd.DataFrame:
    """Cumulative product of the price factors of splits, bonus and right issues, per symbol and date."""
    non_cash = actions[actions["ex_bonus"] | actions["ex_right"] | actions["adj_event"].isin(["unmarked", "consolidation"])]
    f = non_cash.sort_values("date")[["symbol", "date", "adj_ratio"]].copy()
    f["factor"] = f.groupby("symbol")["adj_ratio"].cumprod()
    return f[["symbol", "date", "factor"]]


def _ns(frame: pd.DataFrame, col: str) -> pd.DataFrame:
    """Same datetime unit on both sides of an as-of merge (parquet files mix us and ns)."""
    return frame.assign(**{col: pd.to_datetime(frame[col]).astype("datetime64[ns]")})


def _asof(left: pd.DataFrame, right: pd.DataFrame, on_right: str, cols: list[str]) -> pd.DataFrame:
    right = _ns(right.dropna(subset=[on_right]), on_right).sort_values(on_right)
    merged = pd.merge_asof(_ns(left, "date").sort_values("date"), right[["symbol", on_right, *cols]], left_on="date",
                           right_on=on_right, by="symbol", direction="backward")
    return merged.drop(columns=[on_right]) if on_right != "date" else merged


def factor_at(frame: pd.DataFrame, factors: pd.DataFrame, date_col: str, name: str) -> pd.Series:
    """Split factor in force on each row's ``date_col`` (1.0 before any event)."""
    left = _ns(frame[["symbol", date_col]].reset_index().rename(columns={date_col: "date"}), "date")
    merged = pd.merge_asof(left.sort_values("date"), _ns(factors, "date").sort_values("date"), on="date", by="symbol",
                           direction="backward")
    return merged.set_index("index")["factor"].reindex(frame.index).fillna(1.0).rename(name)


def dividend_yield(panel: pd.DataFrame, actions: pd.DataFrame, factors: pd.DataFrame) -> pd.Series:
    """Cash dividends paid over the last 365 days on today's shares / close (estimated from ex-dates)."""
    pay = actions[actions["ex_dividend"] & actions["adj_event"].eq("marked") & ~actions["ex_bonus"] & ~actions["ex_right"]
                  & (actions["prev_close"] > actions["ldcp"])].copy()
    pay["dps"] = pay["prev_close"] - pay["ldcp"]
    pay["f_pay"] = factor_at(pay, factors, "date", "f_pay")
    pay["dps_base"] = pay["dps"] / pay["f_pay"]  # in units that later events rescale by factor(t)
    pay = pay.sort_values("date")
    pay["cum"] = pay.groupby("symbol")["dps_base"].cumsum()
    cum = _ns(pay[["symbol", "date", "cum"]], "date")

    def cum_at(dates: pd.Series) -> pd.Series:
        left = _ns(pd.DataFrame({"symbol": panel["symbol"], "date": dates}).reset_index(), "date")
        m = pd.merge_asof(left.sort_values("date"), cum, on="date", by="symbol", direction="backward")
        return m.set_index("index")["cum"].reindex(panel.index).fillna(0.0)

    # Paid in the last 365 days = cumulative total today - cumulative total 365 days ago.
    dps = (cum_at(panel["date"]) - cum_at(panel["date"] - pd.Timedelta(days=365))) * panel["f_now"]
    return (dps / panel["close"]).where(panel["close"] > 0)


def market_cap(panel: pd.DataFrame, shares: pd.DataFrame, factors: pd.DataFrame) -> pd.Series:
    """Market cap in Rs thousand per row of ``panel`` (symbol, date, close) from PSX page share counts.

    Shares: the latest copy known by date t (copy date + 1), else the first copy carried back,
    moved across splits, bonus and right issues with the corporate-action factors.
    """
    f_now = factor_at(panel, factors, "date", "f_now")
    sh = shares.assign(known=shares["copy"] + pd.Timedelta(days=1))
    sh["f_copy"] = factor_at(sh, factors, "copy", "f_copy")
    sh["shares_base"] = sh["shares"] * sh["f_copy"]  # shares x price factor is unchanged by splits and bonus
    merged = _asof(panel.reset_index(), sh, "known", ["shares_base"]).set_index("index").reindex(panel.index)
    first = sh.sort_values("copy").drop_duplicates("symbol").set_index("symbol")["shares_base"]
    base = merged["shares_base"].fillna(panel["symbol"].map(first))
    return panel["close"] * base / f_now / 1000.0


def build_features() -> pd.DataFrame:
    cfg = load_config("fundamentals")["psx_pages"]
    processed = data_path("processed")
    values = pd.read_parquet(processed / VALUES_FILE)
    shares = pd.read_parquet(processed / SHARES_FILE)
    actions = pd.read_parquet(processed / "corporate_actions.parquet")
    panel = pd.read_parquet(processed / FEATURES_FILE, columns=["symbol", "date", "sector_code", "close", "in_universe"])

    std = standard_items(values, cfg["revenue_items"], cfg["profit_item"])
    t = trailing(quarterly(std))
    t = t[t["ttm"].notna()]
    # Quarterly TTM first; annual figures fill the periods without four consecutive quarters.
    t = pd.concat([t, annual_rows(std)], ignore_index=True).drop_duplicates(["symbol", "item", "p"], keep="first")
    results = latest_by_known_date(t)
    log.info("Result rows: %d for %d symbols", len(results), results["symbol"].nunique())

    factors = split_factor(actions)
    panel["f_now"] = factor_at(panel, factors, "date", "f_now")  # used by dividend_yield
    panel["mcap_thousands"] = market_cap(panel, shares, factors)

    res = results.rename(columns={"known_date": "result_known"})
    cols = [c for c in ["ttm_profit", "ttm_revenue", "ttm_growth_profit", "ttm_growth_revenue", "yoy_q_profit"] if c in res.columns]
    out = _asof(panel.reset_index(), res.assign(result_date=res["result_known"]), "result_known", cols + ["result_date"])
    out = out.set_index("index").reindex(panel.index)

    f = pd.DataFrame({"symbol": panel["symbol"], "date": panel["date"]}, index=panel.index)
    mcap = panel["mcap_thousands"].where(panel["mcap_thousands"] > 0)
    f["fund_ey_ttm"] = out["ttm_profit"] / mcap
    f["fund_sales_yield_ttm"] = out["ttm_revenue"] / mcap
    f["fund_margin_ttm"] = (out["ttm_profit"] / out["ttm_revenue"]).where(out["ttm_revenue"] > 0)
    f["fund_profit_growth_ttm"] = out["ttm_growth_profit"]
    f["fund_sales_growth_ttm"] = out["ttm_growth_revenue"]
    f["fund_profit_yoy_q"] = out["yoy_q_profit"]
    f["fund_loss"] = (out["ttm_profit"] < 0).astype(float).where(out["ttm_profit"].notna())
    f["fund_days_since_result"] = (panel["date"] - out["result_date"]).dt.days
    f["fund_dividend_yield"] = dividend_yield(panel, actions, factors)

    uni = panel["in_universe"].fillna(False).astype(bool)
    for c in RANKED:
        f[f"{c}_rank"] = f[c].where(uni).groupby(f["date"]).rank(pct=True)
    f["fund_ey_ttm_sector_rank"] = f["fund_ey_ttm"].where(uni).groupby([f["date"], panel["sector_code"]]).rank(pct=True)

    path = processed / OUTPUT_FILE
    f.to_parquet(path, index=False)
    covered = f.loc[uni, "fund_ey_ttm"].notna().groupby(f.loc[uni, "date"].dt.year).mean().round(2)
    log.info("Share of universe rows with TTM earnings yield, by year: %s", covered.to_dict())
    log.info("Wrote %s (%d rows)", path, len(f))
    return f


def main() -> None:
    from psx_ai.fundamentals import psx_pages

    psx_pages.build()
    build_features()


if __name__ == "__main__":
    main()
