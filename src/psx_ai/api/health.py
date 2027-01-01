"""Company health: profitability, debt, liquidity, cash flow, growth and dividends from SBP data.

Non-financial companies use SBP's "Financial Statements Analysis of Companies (Non-Financial)
Listed at PSX" (data/processed/sbp_items.parquet, built by psx_ai.fundamentals.sbp); banks use
SBP's financial-sector analysis (bank_items.parquet, psx_ai.fundamentals.banks). Figures are in
thousand rupees, by fiscal year.

Each measure is ranked against the same sector in the same fiscal year (configs/fundamentals.yaml
``health``). This describes a company; it is not a prediction: the fundamental tests found that
these figures do not improve the short-term stock model.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

POINTS = {"Strong": 2, "Average": 1, "Weak": 0}


def _ratio(num: pd.Series, den: pd.Series, positive_den: bool = True) -> pd.Series:
    den = den.where(den > 0) if positive_den else den.where(den != 0)
    return num / den


def company_measures(items: pd.DataFrame, basis_change: float) -> pd.DataFrame:
    """One row per company and fiscal year with the health measures (fractions, not percent)."""
    d = items.sort_values(["symbol", "year"]).copy()
    g = d.groupby("symbol", sort=False)
    out = d[["symbol", "year", "period_end"]].copy()
    out["roe"] = _ratio(d["pat"], d["equity"])
    out["net_margin"] = _ratio(d["pat"], d["sales"])
    out["gross_margin"] = _ratio(d["gross_profit"], d["sales"])
    out["debt_ratio"] = _ratio(d["current_liab"].fillna(0) + d["noncurrent_liab"].fillna(0), d["total_assets"])
    # No finance cost at all: no interest burden, so cover is shown as missing but never Weak.
    out["interest_cover"] = _ratio(d["ebit"], d["fin_expense"])
    out["current_ratio"] = _ratio(d["current_assets"], d["current_liab"])
    out["cfo_assets"] = _ratio(d["cfo"], d["total_assets"])
    prev_sales, prev_pat, prev_assets = g["sales"].shift(), g["pat"].shift(), g["total_assets"].shift()
    consecutive = g["year"].diff() == 1
    out["sales_growth"] = (_ratio(d["sales"], prev_sales) - 1).where(consecutive)
    out["profit_growth"] = ((d["pat"] - prev_pat) / prev_pat.abs().where(prev_pat != 0)).where(consecutive)
    out["payout"] = _ratio(d["cash_dividends"].fillna(0), d["pat"])
    assets_change = _ratio(d["total_assets"], prev_assets) - 1
    out["basis_flag"] = (consecutive & (assets_change.abs() > basis_change)
                         & (out["sales_growth"].abs() > basis_change)).fillna(False)
    out["no_finance_cost"] = d["fin_expense"].fillna(0) <= 0
    return out.replace([np.inf, -np.inf], np.nan)


def bank_measures(items: pd.DataFrame) -> pd.DataFrame:
    d = items.sort_values(["symbol", "year"]).copy()
    g = d.groupby("symbol", sort=False)
    out = d[["symbol", "year", "period_end"]].copy()
    out["roe"] = _ratio(d["pat"], d["equity"])
    out["roa"] = _ratio(d["pat"], d["assets"])
    out["nim"] = _ratio(d["net_markup"], d["assets"])
    out["npl"] = _ratio(d["npl"], d["gross_adv"])
    out["coverage"] = _ratio(d["provisions"], d["npl"])
    out["capital"] = _ratio(d["equity"], d["assets"])
    out["adr"] = _ratio(d["gross_adv"], d["deposits"])
    prev = g["pat"].shift()
    out["profit_growth"] = ((d["pat"] - prev) / prev.abs().where(prev != 0)).where(g["year"].diff() == 1)
    out["basis_flag"] = False
    return out.replace([np.inf, -np.inf], np.nan)


def peer_ranks(measures: pd.DataFrame, sectors: pd.Series, specs: dict, min_peers: int) -> pd.DataFrame:
    """Percentile of each measure among the same sector and year (1 = best), plus peer medians.

    When a sector has fewer than ``min_peers`` companies with a value that year, all companies
    of that year are the peer group instead.
    """
    m = measures.copy()
    m["sector"] = m["symbol"].map(sectors).fillna("Other")
    for key, spec in specs.items():
        col = m[key]
        by_sector = col.groupby([m["sector"], m["year"]])
        by_year = col.groupby(m["year"])
        n_sector = by_sector.transform("count")
        use_sector = n_sector >= min_peers
        asc = spec["better"] != "lower"
        rank_sector = by_sector.rank(pct=True, ascending=asc)
        rank_year = by_year.rank(pct=True, ascending=asc)
        m[f"{key}_rank"] = rank_sector.where(use_sector, rank_year) if spec["better"] != "none" else np.nan
        m[f"{key}_median"] = by_sector.transform("median").where(use_sector, by_year.transform("median"))
        m[f"{key}_peers"] = np.where(use_sector, "sector", "all")
    return m


def status(value, rank, spec: dict, cfg: dict, no_finance_cost: bool = False) -> str | None:
    if value is None or pd.isna(value):
        return None
    if spec["better"] == "none":
        return None
    if "guard_below" in spec and value < spec["guard_below"] and not no_finance_cost:
        return "Weak"
    if "guard_above" in spec and value > spec["guard_above"]:
        return "Weak"
    if rank is None or pd.isna(rank):
        return None
    if rank >= cfg["strong_rank"]:
        return "Strong"
    if rank <= cfg["weak_rank"]:
        return "Weak"
    return "Average"


def _f(v) -> float | None:
    return None if v is None or pd.isna(v) else float(v)


def overall_status(group_status: list[dict], period_end, as_of, cfg: dict) -> str | None:
    """One badge for the company: the average of its group statuses (configs/fundamentals.yaml
    health.overall). None with too few rated groups or when the latest year is too old."""
    rule = cfg["overall"]
    pts = [POINTS[g["status"]] for g in group_status if g["status"]]
    if len(pts) < rule["min_groups"]:
        return None
    if as_of is not None and (pd.Timestamp(as_of) - pd.Timestamp(period_end)).days > rule["max_age_days"]:
        return None
    avg = sum(pts) / len(pts)
    return "Strong" if avg >= rule["strong_points"] else "Weak" if avg < rule["weak_points"] else "Average"


def health_badges(ranked: pd.DataFrame, specs: dict, cfg: dict, kind: str, as_of) -> pd.DataFrame:
    """Overall badge and fiscal year of every company in ``ranked`` (index: symbol)."""
    rows = []
    for symbol, part in ranked.groupby("symbol", sort=False):
        h = company_health(symbol, part, specs, cfg, kind, as_of)
        if h:
            rows.append({"symbol": symbol, "health": h["overall"], "health_year": h["fiscal_year"]})
    return pd.DataFrame(rows, columns=["symbol", "health", "health_year"]).set_index("symbol")


def company_health(symbol: str, ranked: pd.DataFrame, specs: dict, cfg: dict, kind: str,
                   as_of=None) -> dict | None:
    rows = ranked[ranked["symbol"] == symbol].sort_values("year")
    if rows.empty:
        return None
    latest = rows.iloc[-1]
    measures, groups = [], {}
    for key, spec in specs.items():
        value = _f(latest[key])
        # Growth across a possible change of reporting basis is shown but not judged.
        judged = not (spec["group"] == "Growth" and bool(latest["basis_flag"]))
        st = status(value, latest[f"{key}_rank"], spec, cfg, bool(latest.get("no_finance_cost", False))) if judged else None
        measures.append({
            "key": key, "label": spec["label"], "group": spec["group"], "better": spec["better"],
            "value": value, "peer_median": _f(latest[f"{key}_median"]), "peers": latest[f"{key}_peers"],
            "status": st, "flag": None if judged else "basis_change",
            "note": "No finance cost" if key == "interest_cover" and bool(latest.get("no_finance_cost", False)) else None,
        })
        if st:
            groups.setdefault(spec["group"], []).append(POINTS[st])
    group_status = []
    for name in dict.fromkeys(s["group"] for s in specs.values()):
        pts = groups.get(name)
        if not pts:
            group_status.append({"group": name, "status": None})
            continue
        avg = sum(pts) / len(pts)
        group_status.append({"group": name, "status": "Strong" if avg >= 1.5 else "Weak" if avg < 0.75 else "Average"})
    hist = rows.tail(cfg["history_years"])
    history = [{"year": int(r["year"]), **{k: _f(r[k]) for k in specs}, **{f"{k}_median": _f(r[f"{k}_median"]) for k in specs},
                "basis_flag": bool(r["basis_flag"])} for _, r in hist.iterrows()]
    return {
        "symbol": symbol, "kind": kind, "sector": latest["sector"],
        "fiscal_year": int(latest["year"]), "period_end": str(pd.Timestamp(latest["period_end"]).date()),
        "groups": group_status, "measures": measures, "history": history,
        "overall": overall_status(group_status, latest["period_end"], as_of, cfg),
        "years_available": [int(y) for y in rows["year"]],
    }
