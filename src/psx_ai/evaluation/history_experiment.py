"""Try 12 (Test H): does training from 2003 instead of 2014 improve the live model?

Test A = the live LightGBM setup (43 technical and market features, configs/model.yaml settings,
universe, labels and gaps) on data/processed/features.parquet (PSX files, 2014 onwards).
Test H = exactly the same on data/processed/history/features.parquet (ksestocks 2003-2013 joined
to the PSX files, psx_ai.data.history).

Both score exactly the same rows, Test A's own test rows (the live features): each test year from
2018, expanding window, with the fixed gate in configs/fundamentals.yaml ``experiment.gate``. Test H
trains on the history file up to the same date as Test A in every fold. Test H is also tested on
2008-2017; that part is reported only and is not part of the gate. Before training, the history
file must reproduce the live file from IDENTITY_FROM (check_identity), so that only the training
history differs.

Nothing here changes the live models. Output: reports/history_experiment_h<horizons>.md and
data/processed/history/history_oos_h{h}.parquet.

Usage::

    python -m psx_ai.evaluation.history_experiment [--horizon 5 ...]
"""

from __future__ import annotations

import argparse
from datetime import datetime
from pathlib import Path

import lightgbm as lgb
import numpy as np
import pandas as pd

from psx_ai.config import PROJECT_ROOT, data_path, load_config
from psx_ai.data.history import history_dir
from psx_ai.evaluation.backtest import backtest, summarize
from psx_ai.evaluation.walk_forward import classification_metrics, walk_forward_folds
from psx_ai.features.build import FEATURES_FILE
from psx_ai.features.technical import FEATURE_COLUMNS
from psx_ai.fundamentals.experiment import _fmt_metrics, score_oos, walk_forward
from psx_ai.logging_utils import get_logger

log = get_logger(__name__)

TEST = "H"
# From here on both files must be identical (well past the longest rolling window after 2014).
IDENTITY_FROM = pd.Timestamp("2016-01-01")
# Extra test years for Test H only (reported, not gated).
SIDE_FIRST_YEAR = 2008
# A symbol absent for longer than this across the 2013/2014 join counts as reappearing.
REAPPEAR_DAYS = 90
# Features computed from the stock's own prices and volume (not from the universe that day).
PER_STOCK_FEATURES = [*FEATURE_COLUMNS[:FEATURE_COLUMNS.index("trade_ratio_20") + 1], "day_of_week"]


def load(path: Path, horizons: list[int], universe_only: bool = True, since: pd.Timestamp | None = None) -> pd.DataFrame:
    cols = ["symbol", "date", "in_universe", *FEATURE_COLUMNS]
    for h in horizons:
        cols += [f"label_{h}", f"fwd_ret_{h}"]
    df = pd.read_parquet(path, columns=list(dict.fromkeys(cols)))
    df["date"] = df["date"].astype("datetime64[ns]")
    if since is not None:
        df = df[df["date"] >= since]
    if universe_only:
        df = df[df["in_universe"].fillna(False).astype(bool)]
    df = df.reset_index(drop=True)
    df["has_extra"] = True  # every row is "covered": there is no extra feature group
    return df.sort_values(["date", "symbol"]).reset_index(drop=True)


def reappearing_symbols(eod: pd.DataFrame, psx_start: pd.Timestamp) -> set[str]:
    """Symbols that traded before psx_start and first appear in PSX's files more than
    REAPPEAR_DAYS later. Test A sees them as new listings (60-session warm-up), the history file
    knows they existed, so their rolling values may differ for a while."""
    before = eod[eod["date"] < psx_start].groupby("symbol")["date"].max()
    after = eod[eod["date"] >= psx_start].groupby("symbol")["date"].min()
    both = pd.concat([before.rename("last_old"), after.rename("first_psx")], axis=1, join="inner")
    return set(both.index[(both["first_psx"] - both["last_old"]).dt.days > REAPPEAR_DAYS])


def _differences(x: pd.DataFrame, y: pd.DataFrame, columns: list[str]) -> dict[str, int]:
    diff = {}
    for c in columns:
        u, v = x[c].to_numpy(dtype=float), y[c].to_numpy(dtype=float)
        # pandas rolling windows keep running sums, so values carry float noise (seen: up to 2e-8)
        # from the longer series before them; a real difference is far larger.
        same = np.isclose(u, v, rtol=1e-6, atol=1e-9) | (np.isnan(u) & np.isnan(v))
        if not same.all():
            diff[c] = int((~same).sum())
    return diff


def check_identity(a: pd.DataFrame, h: pd.DataFrame, panel_h: pd.DataFrame, reappearing: set[str],
                   features: list[str], labels: list[str]) -> dict:
    """Raise unless the history file reproduces the live file from IDENTITY_FROM.

    1. Per-stock features and forward returns: equal on every Test A universe row, except for
       reappearing symbols.
    2. Every feature and label (incl. cross-sectional ones such as market averages and ranks):
       equal on the rows of all other symbols, on every date that a reappearing symbol does not
       affect. A date is affected when the universe differs, or when a reappearing symbol in the
       universe has different per-stock values (its longer history). Affected dates are counted.
    """
    x = a[a["date"] >= IDENTITY_FROM].set_index(["date", "symbol"])
    y = panel_h[panel_h["date"] >= IDENTITY_FROM].set_index(["date", "symbol"])
    keep = ~x.index.get_level_values("symbol").isin(reappearing)
    xs = x[keep]
    missing = xs.index.difference(y.index)
    if len(missing):
        raise ValueError(f"{len(missing)} Test A rows from {IDENTITY_FROM.date()} are missing in the history file")
    per_stock = [c for c in features if c in PER_STOCK_FEATURES] + [c for c in labels if c.startswith("fwd_ret_")]
    diff = _differences(xs, y.loc[xs.index], per_stock)
    if diff:
        raise ValueError(f"Per-stock values differ from {IDENTITY_FROM.date()}: {diff}")

    ua = set(x.index)
    uh = set(h[h["date"] >= IDENTITY_FROM].set_index(["date", "symbol"]).index)
    differing = ua.symmetric_difference(uh)
    bad_dates = {d for d, _ in differing}
    if {s for _, s in uh - ua} - reappearing:
        raise ValueError(f"Universe rows only in H for symbols that are not reappearing: {sorted({s for _, s in uh - ua} - reappearing)[:10]}")
    xr = x[~keep]
    xr = xr[xr.index.isin(y.index)]
    yr = y.loc[xr.index]
    changed = np.zeros(len(xr), dtype=bool)
    for c in per_stock:
        u, v = xr[c].to_numpy(dtype=float), yr[c].to_numpy(dtype=float)
        changed |= ~(np.isclose(u, v, rtol=1e-6, atol=1e-9) | (np.isnan(u) & np.isnan(v)))
    affected = bad_dates | set(xr.index.get_level_values("date")[changed])

    xd = xs[~xs.index.get_level_values("date").isin(list(affected))]
    diff = _differences(xd, y.loc[xd.index], [*features, *labels])
    if diff:
        raise ValueError(f"Values differ on dates no reappearing symbol affects: {diff}")
    n_dates = x.index.get_level_values("date").nunique()
    return {"rows": len(x), "per_stock_rows": len(xs), "reappearing_symbols": len(reappearing),
            "universe_rows_differing": len(differing), "dates_with_different_universe": len(bad_dates),
            "affected_dates": len(affected), "dates": n_dates, "fully_checked_rows": len(xd),
            "columns": len(features) + len(labels)}


def side_years(pred: pd.DataFrame, h: int, bt_cfg: dict) -> dict:
    """Test H on 2008-2017: AUC per test year and the backtest (reported only)."""
    label, fwd = f"label_{h}", f"fwd_ret_{h}"
    scored = pred[pred[label].notna()]
    years = []
    for year, part in scored.groupby("fold"):
        m = classification_metrics(part, label, fwd)
        if m:
            years.append({"test_year": year, "rows": len(part), "auc_H": m["auc"], "rank_ic": m["rank_ic"]})
    bt = summarize(backtest(pred, h, bt_cfg["top_k"], bt_cfg["cost_per_side"]), h)
    overall = classification_metrics(scored, label, fwd)
    return {"years": pd.DataFrame(years), "backtest": bt, "auc": overall.get("auc")}


def train_on_history(a: pd.DataFrame, hist: pd.DataFrame, h: int, first_year: int, gap: int, params: dict) -> pd.DataFrame:
    """Test H on Test A's own test rows: each fold trains on the history file up to the same
    train_end as Test A, then scores A's test rows (the live features)."""
    label = f"label_{h}"
    preds = []
    for fold in walk_forward_folds(a["date"], first_year, gap):
        train = hist[(hist["date"] <= fold.train_end) & hist[label].notna()]
        test = a[(a["date"] >= fold.test_start) & (a["date"] <= fold.test_end)]
        model = lgb.LGBMClassifier(**params).fit(train[FEATURE_COLUMNS], train[label].astype(int))
        out = test[["date", "symbol"]].copy()
        out[f"prob_{TEST}"] = model.predict_proba(test[FEATURE_COLUMNS])[:, 1]
        preds.append(out)
        log.info("[h=%d] Test H, test %d: %d train rows (from %s)", h, fold.year, len(train), train["date"].min().date())
    return pd.concat(preds, ignore_index=True)


def compare(h: int, a: pd.DataFrame, hist: pd.DataFrame, model_cfg: dict, gate: dict) -> dict:
    label = f"label_{h}"
    gap = max(model_cfg["walk_forward"]["embargo"], h + model_cfg["label"]["entry_delay"])
    first_year = model_cfg["walk_forward"]["first_test_year"]
    params = model_cfg["lightgbm"]

    pa = walk_forward(a, FEATURE_COLUMNS, h, first_year, gap, params)
    ph = train_on_history(a, hist, h, first_year, gap, params)
    both = pa.rename(columns={"prob": "prob_A"}).merge(ph, on=["date", "symbol"], how="left", validate="one_to_one")
    if both[f"prob_{TEST}"].isna().any() or len(both) != len(pa):
        raise ValueError(f"[h={h}] Test H did not score every Test A row ({len(ph)} vs {len(pa)})")
    both.to_parquet(history_dir() / f"history_oos_h{h}.parquet", index=False)

    # 2008-2017 exist only in the history file: trained and tested on it (reported only).
    side = walk_forward(hist[hist["date"] < pd.Timestamp(f"{first_year}-01-01")], FEATURE_COLUMNS, h,
                        SIDE_FIRST_YEAR, gap, params)

    res = score_oos(both, h, model_cfg, gate, TEST)
    res["side"] = side_years(side, h, model_cfg["backtest"])
    res["train_rows"] = {"A": int((a["date"] < pd.Timestamp(f"{first_year}-01-01"))[a[label].notna()].sum()),
                         "H": int((hist["date"] < pd.Timestamp(f"{first_year}-01-01"))[hist[label].notna()].sum())}
    return res


def write_report(results: list[dict], horizons: list[int], tries: list[dict], identity: dict, data_stats: dict) -> Path:
    lines = [
        "# History experiment (Try 12): Test A vs Test H",
        "",
        (f"Generated {datetime.now():%Y-%m-%d %H:%M}. Out-of-sample walk-forward results on identical rows "
        "(every test year from 2018, expanding window). Test A = the live LightGBM setup trained on PSX files "
        "from 2014. Test H = the same features, settings, universe and labels trained from 2003 "
        "(ksestocks.com market summaries 2003-2013 joined to the PSX files). Live models are not changed."),
        "",
        ("Both models score exactly the same test rows: Test A's own rows (the live features file). Test H "
        "only trains on the history file, up to the same date as Test A in every fold."),
        "",
        (f"Identity check from {IDENTITY_FROM.date()} passed: per-stock features and forward returns equal on "
        f"{identity['per_stock_rows']:,} of {identity['rows']:,} Test A universe rows (the rest belong to "
        f"{identity['reappearing_symbols']} symbols that traded before 2014 and reappear in PSX's files more than "
        f"{REAPPEAR_DAYS} days later); all {identity['columns']} feature and label columns equal on "
        f"{identity['fully_checked_rows']:,} rows, i.e. every date those symbols do not affect "
        f"({identity['affected_dates']} of {identity['dates']} dates are affected; on "
        f"{identity['dates_with_different_universe']} of them the universe differs by "
        f"{identity['universe_rows_differing']} rows). This only changes Test H's training rows: both tests "
        "score Test A's rows."),
        "",
        ("2003-2013 data rules (configs/data.yaml ksestocks.history, fixed before any result): LDCP = close - change; "
        "a drop beyond the daily lower limit (5% or Re 1) is an unrecorded corporate action and adjusted; in "
        "mid-2008 to mid-2009 such a drop is marked suspicious; payouts below the limit stay unadjusted; stale "
        "closes blanked; incomplete pages dropped."),
        "",
    ]
    if data_stats:
        lines += ["Data build: " + ", ".join(f"{k} {v}" for k, v in data_stats.items()), ""]
    if tries:
        table = pd.DataFrame(tries)
        table.index = range(1, len(table) + 1)
        lines += ["## Tries against the gate so far", "", table.rename_axis("try").to_markdown(), ""]
    for r in results:
        lines += [f"## Horizon {r['h']} sessions", "",
                  (f"**Gate: {'PASSED' if r['passed'] else 'NOT PASSED'}** (AUC gain {r['gain']:+.4f}; better in "
                  f"{r['better_years']} of {r['n_years']} test years)"), ""]
        lines += [f"- {name}: {'yes' if ok else 'no'}" for name, ok in r["checks"].items()] + [""]
        lines += [f"Labelled rows before the first test year: A {r['train_rows']['A']:,}, H {r['train_rows']['H']:,}.", ""]
        lines += ["### All test rows (2018 onwards)", "", _fmt_metrics(r, "overall"), "",
                  "### Per test year", "", r["years"].to_markdown(index=False, floatfmt=".4f"), "",
                  "### Backtest (top 10, 0.20% cost per side)", "",
                  pd.DataFrame(r["backtests"]).to_markdown(floatfmt=".4f"), ""]
        s = r["side"]
        if not s["years"].empty:
            lines += [f"### Test H on 2008-2017 (reported only, not part of the gate; AUC {s['auc']:.4f})", "",
                      s["years"].to_markdown(index=False, floatfmt=".4f"), "",
                      s["backtest"].to_markdown(floatfmt=".4f"), ""]
    path = PROJECT_ROOT / "reports" / f"history_experiment_h{'_'.join(str(h) for h in horizons)}.md"
    path.write_text("\n".join(lines), encoding="utf-8")
    log.info("Wrote %s", path)
    return path


def run(horizons: list[int] | None = None) -> list[dict]:
    cfg = load_config("fundamentals")["experiment"]
    model_cfg = load_config("model")
    horizons = horizons or model_cfg["label"]["horizons"]
    a = load(data_path("processed") / FEATURES_FILE, horizons)
    hist = load(history_dir() / FEATURES_FILE, horizons)
    label_cols = [c for h in horizons for c in (f"label_{h}", f"fwd_ret_{h}")]
    eod = pd.read_parquet(history_dir() / "eod_equities.parquet", columns=["symbol", "date"])
    eod["date"] = eod["date"].astype("datetime64[ns]")
    psx_start = pd.read_parquet(data_path("processed") / "eod_equities.parquet", columns=["date"])["date"].min()
    reappearing = reappearing_symbols(eod, pd.Timestamp(psx_start))
    panel_h = load(history_dir() / FEATURES_FILE, horizons, universe_only=False, since=IDENTITY_FROM)
    identity = check_identity(a, hist, panel_h, reappearing, FEATURE_COLUMNS, label_cols)
    del panel_h
    log.info("Identity check passed: %s. Rows A %d (from %s), H %d (from %s)", identity,
             len(a), a["date"].min().date(), len(hist), hist["date"].min().date())
    data_stats = {"universe rows A": f"{len(a):,}", "universe rows H": f"{len(hist):,}",
                  "first universe date H": hist["date"].min().date().isoformat()}
    results = []
    for h in horizons:
        results.append(compare(h, a, hist, model_cfg, cfg["gate"]))
        write_report(results, horizons, cfg.get("tries", []), identity, data_stats)  # keep partial results
        r = results[-1]
        log.info("[h=%d] AUC A %.4f, H %.4f, gate %s", h, r["overall"]["A"]["auc"], r["overall"][TEST]["auc"],
                 "passed" if r["passed"] else "not passed")
    return results


def main() -> None:
    parser = argparse.ArgumentParser(description="Try 12: train from 2003 instead of 2014 (Test A vs Test H)")
    parser.add_argument("--horizon", type=int, action="append", help="horizon in sessions (repeatable)")
    args = parser.parse_args()
    run(args.horizon)


if __name__ == "__main__":
    main()
