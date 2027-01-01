"""Try 13 (Test HB3): do fundamentals help the model trained from 2003 (try 12)?

Test H = the 43 live features trained on the history file (2003 onwards). Test HB3 = the same plus
Test B3's 23 fundamental ranks (12 SBP, 10 bank, 1 earnings surprise), merged by symbol and date
onto the history file and the live file. Both train on the history file up to the same train_end
as the live walk-forward and score exactly the live file's test rows, with the live settings,
folds and gaps. The gate (configs/fundamentals.yaml experiment.gate) is applied per horizon, HB3
against H; on the horizons in history_fundamental.also_against_A (live model still Test A) also
HB3 against try 12's saved Test A predictions. Rules: configs/fundamentals.yaml
history_fundamental, declared before the run.

Nothing here changes the live models. Output: reports/history_fundamental_experiment_h<h>.md and
data/processed/history/history_fundamental_oos_h{h}.parquet.

Usage::

    python -m psx_ai.evaluation.history_fundamental_experiment [--horizon 5 ...]
"""

from __future__ import annotations

import argparse
from datetime import datetime
from pathlib import Path

import lightgbm as lgb
import pandas as pd

from psx_ai.config import PROJECT_ROOT, data_path, load_config
from psx_ai.data.history import history_dir
from psx_ai.evaluation.history_experiment import load
from psx_ai.evaluation.walk_forward import walk_forward_folds
from psx_ai.features.build import FEATURES_FILE
from psx_ai.features.technical import FEATURE_COLUMNS
from psx_ai.fundamentals.experiment import _fmt_metrics, score_oos, test_spec
from psx_ai.logging_utils import get_logger

log = get_logger(__name__)


def with_fundamentals(df: pd.DataFrame, parts: list[tuple[str, list[str]]]) -> pd.DataFrame:
    """Merge the fundamental feature files (symbol, date) onto df; has_extra = any of them known."""
    processed = data_path("processed")
    cols = []
    for file, extra_cols in parts:
        extra = pd.read_parquet(processed / file, columns=["symbol", "date", *extra_cols])
        extra["date"] = extra["date"].astype("datetime64[ns]")
        df = df.merge(extra, on=["symbol", "date"], how="left", validate="many_to_one")
        cols += extra_cols
    df["has_extra"] = df[cols].notna().any(axis=1)
    return df


def train_both(a: pd.DataFrame, hist: pd.DataFrame, h: int, first_year: int, gap: int, params: dict,
               groups: dict[str, list[str]]) -> pd.DataFrame:
    """Every fold: each group's model trains on the history file up to the live train_end and
    scores the live file's test rows."""
    label, fwd = f"label_{h}", f"fwd_ret_{h}"
    preds = []
    for fold in walk_forward_folds(a["date"], first_year, gap):
        train = hist[(hist["date"] <= fold.train_end) & hist[label].notna()]
        test = a[(a["date"] >= fold.test_start) & (a["date"] <= fold.test_end)]
        out = test[["date", "symbol", fwd, label, "has_extra"]].copy()
        out["fold"] = fold.year
        for g, cols in groups.items():
            model = lgb.LGBMClassifier(**params).fit(train[cols], train[label].astype(int))
            out[f"prob_{g}"] = model.predict_proba(test[cols])[:, 1]
        preds.append(out)
        log.info("[h=%d] test %d: %d train rows from %s (%d with fundamentals)", h, fold.year, len(train),
                 train["date"].min().date(), int(train["has_extra"].sum()))
    return pd.concat(preds, ignore_index=True)


def against(both: pd.DataFrame, h: int, model_cfg: dict, gate: dict, base: str, test: str) -> dict:
    """score_oos with ``base`` as the baseline; keys renamed from A to base."""
    res = score_oos(both.assign(prob_A=both[f"prob_{base}"]), h, model_cfg, gate, test)
    res["groups"] = [base, test]
    for key in ("overall", "covered", "backtests"):
        res[key] = {base if g == "A" else g: v for g, v in res[key].items()}
    res["years"] = res["years"].rename(columns={"auc_A": f"auc_{base}"})
    res["base"] = base
    return res


def compare(h: int, a: pd.DataFrame, hist: pd.DataFrame, fund_cols: list[str], cfg: dict,
            model_cfg: dict, gate: dict) -> dict:
    test, base = cfg["test"], cfg["baseline"]
    gap = max(model_cfg["walk_forward"]["embargo"], h + model_cfg["label"]["entry_delay"])
    first_year = model_cfg["walk_forward"]["first_test_year"]
    saved = pd.read_parquet(history_dir() / f"history_oos_h{h}.parquet", columns=["date", "symbol", "prob_A"])
    # The rows of try 12 (its last test date); later sessions arrived after it.
    a = a[a["date"] <= saved["date"].max()]
    both = train_both(a, hist, h, first_year, gap, model_cfg["lightgbm"],
                      {base: FEATURE_COLUMNS, test: FEATURE_COLUMNS + fund_cols})
    both = both.merge(saved, on=["date", "symbol"], how="left", validate="one_to_one")
    if both["prob_A"].isna().any():
        raise ValueError(f"[h={h}] {int(both['prob_A'].isna().sum())} rows have no saved Test A prediction")
    both.to_parquet(history_dir() / f"history_fundamental_oos_h{h}.parquet", index=False)

    runs = [against(both, h, model_cfg, gate, base, test)]
    if h in cfg["also_against_A"]:
        runs.append(against(both, h, model_cfg, gate, "A", test))
    return {"h": h, "runs": runs, "passed": all(r["passed"] for r in runs),
            "rows_with_fundamentals": float(both["has_extra"].mean())}


def write_report(results: list[dict], horizons: list[int], cfg: dict, tries: list[dict], n_features: int) -> Path:
    test, base = cfg["test"], cfg["baseline"]
    lines = [
        f"# History + fundamentals experiment (Try 13): Test {base} vs Test {test}",
        "",
        (f"Generated {datetime.now():%Y-%m-%d %H:%M}. Out-of-sample walk-forward results on identical rows (every "
         f"test year from 2018, expanding window). Test {base} = the 43 live features trained on the history file "
         f"(2003 onwards, try 12). Test {test} = the same plus Test B3's {n_features} fundamental ranks (12 SBP, 10 "
         "bank, 1 earnings surprise). Both train on the history file up to the live train_end in every fold and "
         "score exactly the live file's test rows (the rows of try 12). Live models are not changed."),
        "",
        ("Fundamentals exist only from 2014-08 (SBP), 2020 (earnings surprise) and 2021 (banks); the feature files "
         "end 2026-11-06. Rows outside that have them missing. 'Covered' below = test rows with at least one "
         "fundamental value."),
        "",
        (f"Gate per horizon ({test} against {base}); on {', '.join(map(str, cfg['also_against_A']))} also against "
         "Test A (the live model there, try 12's saved predictions). Rules: configs/fundamentals.yaml "
         "history_fundamental, declared before the run."),
        "",
    ]
    if tries:
        table = pd.DataFrame(tries)
        table.index = range(1, len(table) + 1)
        lines += ["## Tries against the gate so far", "", table.rename_axis("try").to_markdown(), ""]
    for r in results:
        lines += [f"## Horizon {r['h']} sessions", "",
                  (f"**Gate: {'PASSED' if r['passed'] else 'NOT PASSED'}**. Test rows with fundamentals: "
                   f"{r['rows_with_fundamentals']:.1%}."), ""]
        for run in r["runs"]:
            lines += [(f"### {test} against {run['base']}: {'passed' if run['passed'] else 'not passed'} "
                       f"(AUC gain {run['gain']:+.4f}; better in {run['better_years']} of {run['n_years']} test years)"),
                      ""]
            lines += [f"- {name}: {'yes' if ok else 'no'}" for name, ok in run["checks"].items()] + [""]
            lines += ["All test rows:", "", _fmt_metrics(run, "overall"), "",
                      "Covered rows:", "", _fmt_metrics(run, "covered"), "",
                      "Per test year:", "", run["years"].to_markdown(index=False, floatfmt=".4f"), "",
                      "Backtest (top 10, 0.20% cost per side):", "",
                      pd.DataFrame(run["backtests"]).to_markdown(floatfmt=".4f"), ""]
    path = PROJECT_ROOT / "reports" / f"history_fundamental_experiment_h{'_'.join(map(str, horizons))}.md"
    path.write_text("\n".join(lines), encoding="utf-8")
    log.info("Wrote %s", path)
    return path


def run(horizons: list[int] | None = None) -> list[dict]:
    fund_cfg = load_config("fundamentals")
    cfg, gate = fund_cfg["history_fundamental"], fund_cfg["experiment"]["gate"]
    model_cfg = load_config("model")
    horizons = horizons or cfg["horizons"]
    parts = test_spec(cfg["features_from_test"])["files"]
    fund_cols = [c for _, cols in parts for c in cols]
    a = with_fundamentals(load(data_path("processed") / FEATURES_FILE, horizons), parts)
    hist = with_fundamentals(load(history_dir() / FEATURES_FILE, horizons), parts)
    log.info("Rows: live %d (%.1f%% with fundamentals), history %d (%.1f%%)", len(a), 100 * a["has_extra"].mean(),
             len(hist), 100 * hist["has_extra"].mean())
    results = []
    for h in horizons:
        results.append(compare(h, a, hist, fund_cols, cfg, model_cfg, gate))
        write_report(results, horizons, cfg, fund_cfg["experiment"].get("tries", []), len(fund_cols))
        log.info("[h=%d] %s", h, "; ".join(
            f"{cfg['test']} vs {run['base']}: AUC gain {run['gain']:+.4f}, {run['better_years']}/{run['n_years']} "
            f"years, {'passed' if run['passed'] else 'not passed'}" for run in results[-1]["runs"]))
    return results


def main() -> None:
    parser = argparse.ArgumentParser(description="Try 13: fundamentals on top of the model trained from 2003")
    parser.add_argument("--horizon", type=int, action="append", help="horizon in sessions (repeatable)")
    run(parser.parse_args().horizon)


if __name__ == "__main__":
    main()
