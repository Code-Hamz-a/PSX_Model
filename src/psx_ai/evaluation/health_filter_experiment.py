"""Try 14 (Test F): does avoiding companies with a Weak health badge improve the live model?

Baseline = the live LightGBM of each horizon (configs/fundamentals.yaml health_filter.baseline),
from try 12's saved out-of-sample predictions, so nothing is retrained. Test F = the same ranking
with Weak-badge stocks moved below all others on each day. The badge follows the dashboard rules
(psx_ai.api.health, health.overall) point in time: SBP year Y's badges are used from the last
fiscal year end of that SBP year + usable_after_days (so the peer ranks use no later data) and
not after health.overall.max_age_days from the company's own year end. The fixed gate
(experiment.gate) is applied per horizon.

Nothing here changes the live models. Output: reports/health_filter_experiment_h<h>.md and
data/processed/history/health_filter_oos_h{h}.parquet.

Usage::

    python -m psx_ai.evaluation.health_filter_experiment [--horizon 5 ...]
"""

from __future__ import annotations

import argparse
from datetime import datetime
from pathlib import Path

import pandas as pd

from psx_ai.api import health
from psx_ai.config import PROJECT_ROOT, data_path, load_config
from psx_ai.data.history import history_dir
from psx_ai.fundamentals.experiment import _fmt_metrics, score_oos
from psx_ai.logging_utils import get_logger

log = get_logger(__name__)


def yearly_badges(cfg: dict) -> pd.DataFrame:
    """Badge of every company and SBP year: symbol, year, period_end, health, usable_from."""
    processed = data_path("processed")
    sectors = pd.read_parquet(processed / "symbols.parquet").set_index("symbol")["sector"]
    parts = []
    for kind, file, key in (("bank", "bank_items.parquet", "banks"), ("company", "sbp_items.parquet", "companies")):
        items = pd.read_parquet(processed / file)
        specs = cfg[key]
        measures = (health.company_measures(items, cfg["basis_change"]) if kind == "company"
                    else health.bank_measures(items))
        ranked = health.peer_ranks(measures, sectors, specs, cfg["min_peers"])
        rows = []
        for (symbol, year), part in ranked.groupby(["symbol", "year"], sort=False):
            # The company's rows up to this year: growth needs the year before, status uses this year.
            h = health.company_health(symbol, ranked[(ranked["symbol"] == symbol) & (ranked["year"] <= year)],
                                      specs, cfg, kind)
            rows.append({"symbol": symbol, "year": int(year), "period_end": pd.Timestamp(part["period_end"].iloc[0]),
                         "health": h["overall"] if h else None, "kind": kind})
        parts.append(pd.DataFrame(rows))
    out = pd.concat(parts, ignore_index=True).drop_duplicates(["symbol", "year"], keep="first")
    return out


def point_in_time(rows: pd.DataFrame, badges: pd.DataFrame, usable_after_days: int, max_age_days: int) -> pd.Series:
    """Badge known on each row's date (None when none is usable), aligned to rows.index."""
    b = badges.copy()
    last_end = b.groupby(["kind", "year"])["period_end"].transform("max")
    b["usable_from"] = last_end + pd.Timedelta(days=usable_after_days)
    b = b.sort_values("usable_from")
    left = rows[["date", "symbol"]].reset_index().sort_values("date")
    merged = pd.merge_asof(left, b[["symbol", "usable_from", "period_end", "health"]], left_on="date",
                           right_on="usable_from", by="symbol", direction="backward")
    fresh = (merged["date"] - merged["period_end"]).dt.days <= max_age_days
    merged["badge"] = merged["health"].where(fresh)
    return merged.set_index("index")["badge"].reindex(rows.index)


def compare(h: int, badges: pd.DataFrame, cfg: dict, model_cfg: dict, gate: dict) -> dict:
    fcfg = cfg["health_filter"]
    test, base = fcfg["test"], fcfg["baseline"][h]
    both = pd.read_parquet(history_dir() / f"history_oos_h{h}.parquet")
    both["badge"] = point_in_time(both, badges, fcfg["usable_after_days"], cfg["health"]["overall"]["max_age_days"])
    weak = both["badge"].eq("Weak")
    both["has_extra"] = both["badge"].notna()
    # Weak below all others, order kept within each part; stays a probability in [0, 1] (log loss).
    both[f"prob_{test}"] = (both[f"prob_{base}"] + (~weak).astype(float)) / 2
    both.to_parquet(history_dir() / f"health_filter_oos_h{h}.parquet", index=False)

    res = score_oos(both.assign(prob_A=both[f"prob_{base}"]), h, model_cfg, gate, test)
    res["groups"] = [base, test]
    for key in ("overall", "covered", "backtests"):
        res[key] = {base if g == "A" else g: v for g, v in res[key].items()}
    res["years"] = res["years"].rename(columns={"auc_A": f"auc_{base}", "share_covered": "share_with_badge"})
    res["base"] = base
    label = f"label_{h}"
    scored = both[both[label].notna()]
    res["badges"] = {
        "rows with a badge": f"{both['has_extra'].mean():.1%}",
        "rows with Weak": f"{weak.mean():.1%}",
        "Weak rows beating the median": f"{scored.loc[scored['badge'].eq('Weak'), label].mean():.1%}",
        "other rows beating the median": f"{scored.loc[~scored['badge'].eq('Weak'), label].mean():.1%}",
    }
    return res


def write_report(results: list[dict], horizons: list[int], cfg: dict, badges: pd.DataFrame) -> Path:
    test = cfg["health_filter"]["test"]
    counts = badges.groupby("year")["health"].value_counts().unstack(fill_value=0)
    lines = [
        f"# Health filter experiment (Try 14): live model vs Test {test}",
        "",
        (f"Generated {datetime.now():%Y-%m-%d %H:%M}. Out-of-sample walk-forward predictions of try 12 (every test "
         "year from 2018, expanding window; the same rows for both). Baseline = the live LightGBM of each horizon "
         f"(H on 5, 126, 252; A on 1, 20, 63). Test {test} = the same ranking with stocks whose company-health badge "
         "is Weak moved below all others that day. Nothing is retrained. Live models are not changed."),
        "",
        (f"Point-in-time badge: SBP year Y's badges are used from the last fiscal year end of that SBP year + "
         f"{cfg['health_filter']['usable_after_days']} days and not after {cfg['health']['overall']['max_age_days']} "
         "days from the company's own year end. Rules: configs/fundamentals.yaml health_filter, declared before the run."),
        "",
        "Badges per SBP year (companies and banks):",
        "",
        counts.to_markdown(),
        "",
    ]
    tries = cfg["experiment"].get("tries", [])
    if tries:
        table = pd.DataFrame(tries)
        table.index = range(1, len(table) + 1)
        lines += ["## Tries against the gate so far", "", table.rename_axis("try").to_markdown(), ""]
    for r in results:
        lines += [f"## Horizon {r['h']} sessions", "",
                  (f"**Gate: {'PASSED' if r['passed'] else 'NOT PASSED'}** ({test} against {r['base']}; AUC gain "
                   f"{r['gain']:+.4f}; better in {r['better_years']} of {r['n_years']} test years)"), ""]
        lines += [f"- {name}: {'yes' if ok else 'no'}" for name, ok in r["checks"].items()] + [""]
        lines += [", ".join(f"{k}: {v}" for k, v in r["badges"].items()) + ".", ""]
        lines += ["### All test rows (2018 onwards)", "", _fmt_metrics(r, "overall"), "",
                  "### Rows with a badge", "", _fmt_metrics(r, "covered"), "",
                  "### Per test year", "", r["years"].to_markdown(index=False, floatfmt=".4f"), "",
                  "### Backtest (top 10, 0.20% cost per side)", "",
                  pd.DataFrame(r["backtests"]).to_markdown(floatfmt=".4f"), ""]
    path = PROJECT_ROOT / "reports" / f"health_filter_experiment_h{'_'.join(map(str, horizons))}.md"
    path.write_text("\n".join(lines), encoding="utf-8")
    log.info("Wrote %s", path)
    return path


def run(horizons: list[int] | None = None) -> list[dict]:
    cfg = load_config("fundamentals")
    model_cfg = load_config("model")
    horizons = horizons or sorted(cfg["health_filter"]["baseline"])
    badges = yearly_badges(cfg["health"])
    log.info("Badges: %d company-years, %s", len(badges), badges["health"].value_counts(dropna=False).to_dict())
    results = []
    for h in horizons:
        results.append(compare(h, badges, cfg, model_cfg, cfg["experiment"]["gate"]))
        write_report(results, horizons, cfg, badges)
        r = results[-1]
        log.info("[h=%d] %s vs %s: AUC gain %+.4f, %d/%d years, %s", h, cfg["health_filter"]["test"], r["base"],
                 r["gain"], r["better_years"], r["n_years"], "passed" if r["passed"] else "not passed")
    return results


def main() -> None:
    parser = argparse.ArgumentParser(description="Try 14: avoid Weak company-health stocks in the live ranking")
    parser.add_argument("--horizon", type=int, action="append", help="horizon in sessions (repeatable)")
    run(parser.parse_args().horizon)


if __name__ == "__main__":
    main()
