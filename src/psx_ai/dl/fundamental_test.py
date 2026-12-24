"""Test L (try 9): does the LSTM gain from fundamental features? Run on a GPU (Google Colab).

Test A is the live LSTM set-up (43 technical and market features). Test L adds the 23 fundamental
ranks of Test B3 (SBP companies, banks, earnings surprise) and one coverage flag per source, as
declared in configs/fundamentals.yaml (lstm_fundamental) before the test was run. Both runs read
the same file and use the same rows, folds, settings (configs/dl.yaml) and seed; only the feature
list differs. The gate is configs/fundamentals.yaml experiment.gate, applied per horizon.

Nothing here changes the live models: the runs are saved as models/dl_lstm_fundA and
models/dl_lstm_fundL (fold predictions only, no final model) and the result is
reports/lstm_fundamental_experiment_h5_20.md.

Usage::

    python -m psx_ai.dl.fundamental_test export                    # laptop: dist/colab_fund_test.zip
    python -m psx_ai.dl.fundamental_test run --output-dir RUNS     # Colab: both runs + report
    python -m psx_ai.dl.fundamental_test run --smoke --output-dir RUNS
    python -m psx_ai.dl.fundamental_test report --output-dir RUNS  # report from saved runs
"""

from __future__ import annotations

import argparse
import zipfile
from datetime import datetime
from pathlib import Path

import pandas as pd

from psx_ai.config import PROJECT_ROOT, data_path, load_config
from psx_ai.dl.data import dl_columns, export_dl_dataset
from psx_ai.evaluation.backtest import backtest, summarize
from psx_ai.evaluation.walk_forward import classification_metrics
from psx_ai.features.build import FEATURES_FILE
from psx_ai.features.technical import FEATURE_COLUMNS
from psx_ai.logging_utils import get_logger

log = get_logger(__name__)

DATA_FILE = "dl_dataset_fund.parquet"
NOTEBOOK = "notebooks/lstm_fundamental_colab.ipynb"
RUNS = {"A": "fundA", "L": "fundL"}


def spec() -> tuple[dict, list[str], dict[str, str], list[int]]:
    """The declared test: feature files and columns, coverage flags, horizons."""
    from psx_ai.fundamentals.experiment import test_spec

    cfg = load_config("fundamentals")["lstm_fundamental"]
    source = test_spec(cfg["features_from_test"])
    return source, list(source["features"]), dict(cfg["coverage_flags"]), list(cfg["horizons"])


def feature_lists() -> dict[str, list[str]]:
    _, extra, flags, _ = spec()
    return {"A": list(FEATURE_COLUMNS), "L": [*FEATURE_COLUMNS, *extra, *flags]}


def build_dataset(processed: Path | None = None) -> pd.DataFrame:
    """The deep learning dataset (same rows as dl_dataset.parquet) with the fundamental columns."""
    processed = processed or data_path("processed")
    source, extra, flags, _ = spec()
    horizons = load_config("dl")["horizons"]
    base = export_dl_dataset(pd.read_parquet(processed / FEATURES_FILE, columns=dl_columns(horizons)), horizons)
    base["date"] = base["date"].astype("datetime64[ns]")
    n = len(base)
    for file, cols in source["files"]:
        part = pd.read_parquet(processed / file, columns=["symbol", "date", *cols])
        part["date"] = part["date"].astype("datetime64[ns]")
        base = base.merge(part.drop_duplicates(["symbol", "date"]), on=["symbol", "date"], how="left")
    assert len(base) == n, "merging the fundamental files changed the number of rows"
    for flag, prefix in flags.items():
        base[flag] = base[[c for c in extra if c.startswith(prefix)]].notna().any(axis=1).astype("float32")
    base[extra] = base[extra].astype("float32")
    return base.sort_values(["symbol", "date"]).reset_index(drop=True)


def export(out: Path) -> Path:
    from psx_ai.dl.export import _code_files

    processed = data_path("processed")
    df = build_dataset(processed)
    target = processed / DATA_FILE
    df.to_parquet(target, index=False)
    log.info("%s: %d rows, %d columns, %.0f MB, data to %s", DATA_FILE, len(df), df.shape[1],
             target.stat().st_size / 1e6, df["date"].max().date())
    files = [*_code_files(), PROJECT_ROOT / NOTEBOOK, target]
    out.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as zf:
        for f in dict.fromkeys(files):
            zf.write(f, f.relative_to(PROJECT_ROOT).as_posix())
    log.info("Wrote %s (%.0f MB). Upload it to Google Drive > PSX_AI/", out, out.stat().st_size / 1e6)
    return out


def run(out_root: Path, data_file: Path, smoke: bool = False, device: str | None = None) -> dict[str, pd.DataFrame]:
    """Walk-forward runs A and L (resumable: finished test years are kept)."""
    from psx_ai.dl.train import Runner

    preds = {}
    for test, columns in feature_lists().items():
        runner = Runner("lstm", data_file, out_root, smoke, device, tag=RUNS[test], feature_columns=columns)
        log.info("Test %s: %d features", test, runner.data.n_features)
        preds[test] = runner.run_folds(None)
    return preds


def load_runs(out_root: Path, smoke: bool = False) -> dict[str, pd.DataFrame]:
    out = {}
    for test, tag in RUNS.items():
        folds = sorted((out_root / "models" / f"dl_lstm_{tag}{'_smoke' if smoke else ''}" / "folds").glob("*.parquet"))
        out[test] = pd.concat([pd.read_parquet(f) for f in folds], ignore_index=True)
    return out


def compare(h: int, preds: dict[str, pd.DataFrame], gate: dict, bt_cfg: dict) -> dict:
    """Test A vs Test L for one horizon, on the rows both runs scored."""
    label, fwd = f"label_{h}", f"fwd_ret_{h}"
    keys = ["date", "symbol"]
    both = preds["A"][[*keys, label, fwd, "fold", f"prob_{h}"]].rename(columns={f"prob_{h}": "prob_A"})
    both = both.merge(preds["L"][[*keys, f"prob_{h}"]].rename(columns={f"prob_{h}": "prob_L"}), on=keys)
    scored = both[both[label].notna()]

    def metrics(frame: pd.DataFrame, test: str) -> dict:
        return classification_metrics(frame.assign(prob=frame[f"prob_{test}"]), label, fwd)

    overall = {t: metrics(scored, t) for t in ("A", "L")}
    years = []
    for year, part in scored.groupby("fold"):
        a, b = metrics(part, "A"), metrics(part, "L")
        years.append({"test_year": int(year), "rows": len(part), "auc_A": a["auc"], "auc_L": b["auc"],
                      "auc_gain": b["auc"] - a["auc"]})
    years = pd.DataFrame(years)
    tests = {t: summarize(backtest(both.assign(prob=both[f"prob_{t}"]), h, bt_cfg["top_k"], bt_cfg["cost_per_side"]), h)["strategy"]
             for t in ("A", "L")}
    gain = overall["L"]["auc"] - overall["A"]["auc"]
    better = int((years["auc_gain"] > 0).sum())
    bt_ok = tests["L"]["cagr"] > tests["A"]["cagr"] and tests["L"]["max_drawdown"] >= tests["A"]["max_drawdown"] - 0.05
    checks = {f"AUC gain >= {gate['min_auc_gain']}": gain >= gate["min_auc_gain"],
              f"Better in >= {gate['min_years_better']} test years": better >= gate["min_years_better"],
              "Backtest CAGR higher, drawdown not more than 5 points worse": bool(bt_ok)}
    return {"h": h, "overall": overall, "years": years, "backtests": tests, "gain": gain, "better_years": better,
            "n_years": len(years), "rows": len(scored), "checks": checks, "passed": all(checks.values())}


def write_report(out_root: Path, preds: dict[str, pd.DataFrame], smoke: bool = False) -> Path:
    _, extra, flags, horizons = spec()
    fcfg = load_config("fundamentals")
    bt_cfg = load_config("model")["backtest"]
    results = [compare(h, preds, fcfg["experiment"]["gate"], bt_cfg) for h in horizons]
    lines = ["# LSTM experiment: Test A vs Test L (try 9)", "",
             f"Generated {datetime.now():%Y-%m-%d %H:%M}{' (SMOKE TEST: results are meaningless)' if smoke else ''}. "
             "Out-of-sample walk-forward results on identical rows. Test A = LSTM with the 43 technical and market "
             f"features. Test L = A + {len(extra)} fundamental ranks of Test B3 ({', '.join(extra)}) + coverage "
             f"flags ({', '.join(flags)}). Same rows, folds, settings and seed. Live models are not changed.", ""]
    tries = pd.DataFrame(fcfg["experiment"].get("tries", []))
    if not tries.empty:
        tries.index = range(1, len(tries) + 1)
        lines += ["## Tries against the gate so far", "", tries.rename_axis("try").to_markdown(), ""]
    for r in results:
        lines += [f"## Horizon {r['h']} sessions", "",
                  f"**Gate: {'PASSED' if r['passed'] else 'NOT PASSED'}** (AUC gain {r['gain']:+.4f}; better in "
                  f"{r['better_years']} of {r['n_years']} test years; {r['rows']:,} rows)", ""]
        lines += [f"- {name}: {'yes' if ok else 'no'}" for name, ok in r["checks"].items()] + [""]
        table = pd.DataFrame([{"test": t, "auc": m["auc"], "rank_ic": m["rank_ic"],
                               "top_decile_hit": m["top_decile_hit_rate"]} for t, m in r["overall"].items()])
        lines += [table.to_markdown(index=False, floatfmt=".4f"), "", "### Per test year", "",
                  r["years"].to_markdown(index=False, floatfmt=".4f"), "",
                  "### Backtest (top 10, 0.20% cost per side)", "",
                  pd.DataFrame(r["backtests"]).to_markdown(floatfmt=".4f"), ""]
    path = out_root / "reports" / f"lstm_fundamental_experiment_h{'_'.join(map(str, horizons))}{'_smoke' if smoke else ''}.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines), encoding="utf-8")
    log.info("Wrote %s", path)
    for r in results:
        log.info("[h=%d] AUC A %.4f, L %.4f, gain %+.4f, better in %d of %d years: gate %s", r["h"],
                 r["overall"]["A"]["auc"], r["overall"]["L"]["auc"], r["gain"], r["better_years"], r["n_years"],
                 "PASSED" if r["passed"] else "not passed")
    return path


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Test L: LSTM with and without fundamental features")
    parser.add_argument("action", choices=["export", "run", "report"])
    parser.add_argument("--output-dir", type=Path, default=PROJECT_ROOT)
    parser.add_argument("--data", type=Path, default=PROJECT_ROOT / "data" / "processed" / DATA_FILE)
    parser.add_argument("--out", type=Path, default=PROJECT_ROOT / "dist" / "colab_fund_test.zip")
    parser.add_argument("--smoke", action="store_true", help="tiny run to check the code end to end")
    parser.add_argument("--device", help="cuda / cpu (default: cuda if available)")
    args = parser.parse_args(argv)
    if args.action == "export":
        export(args.out)
        return
    preds = run(args.output_dir, args.data, args.smoke, args.device) if args.action == "run" else load_runs(args.output_dir, args.smoke)
    write_report(args.output_dir, preds, args.smoke)


if __name__ == "__main__":
    main()
