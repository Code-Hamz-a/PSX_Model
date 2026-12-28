"""Does adding a feature group improve the model? Walk-forward comparison on identical rows.

Test A uses the 43 technical and market features. Test B adds the fundamental features (PSX
company pages); Test C adds the announcement features (PSX announcement titles). Every test uses
the same LightGBM settings, the same rows, folds and gaps as the baseline (configs/model.yaml),
and the acceptance gate in configs/fundamentals.yaml, fixed before running.

Nothing here changes the live models. Output: reports/<name>_experiment_h<horizons>.md and
data/processed/<name>_oos_h{h}.parquet.

Usage::

    psx-fundamental-experiment                         # Test B, horizons from the config
    psx-fundamental-experiment --test C --horizon 20
    psx-fundamental-experiment --test B2
"""

from __future__ import annotations

import argparse
from datetime import datetime

import lightgbm as lgb
import pandas as pd

from psx_ai.config import PROJECT_ROOT, data_path, load_config
from psx_ai.evaluation.backtest import backtest, summarize
from psx_ai.evaluation.walk_forward import classification_metrics, walk_forward_folds
from psx_ai.features.build import FEATURES_FILE
from psx_ai.features.technical import FEATURE_COLUMNS
from psx_ai.fundamentals import announcement_text, announcements, banks, economy, features, international, sbp, surprise
from psx_ai.logging_utils import get_logger

log = get_logger(__name__)


def test_spec(test: str) -> dict:
    """Name, extra feature columns, their file, and the column that marks a covered row."""
    if test == "B":
        return {"name": "fundamental", "label": "fundamental features from archived PSX company pages",
                "features": features.MODEL_FEATURES, "file": features.OUTPUT_FILE, "marker": "fund_ey_ttm",
                "timing": "Every fundamental value enters only from its known_date (the day after the company's "
                          "result announcement where found)."}
    if test == "B2":
        return {"name": "sbp", "label": "fundamental features from SBP's analysis of listed non-financial companies",
                "features": sbp.model_features(), "file": sbp.OUTPUT_FILE, "marker": "sbp_roa",
                "timing": "Every SBP fiscal year enters only from its known_date (the day after the company's annual "
                          "result announcement where found, else fiscal year end + 150 days) and stops being used "
                          "550 days after the fiscal year end."}
    if test == "B3":
        parts = [(sbp.OUTPUT_FILE, sbp.model_features()), (banks.OUTPUT_FILE, banks.model_features()),
                 (surprise.OUTPUT_FILE, surprise.model_features())]
        return {"name": "phase3", "label": "SBP fundamentals incl. FY2024-25, bank fundamentals and the earnings surprise",
                "features": [c for _, cols in parts for c in cols], "files": parts, "marker": None,
                "timing": "SBP and bank years enter from the day after the annual result announcement (else year end "
                          "+ 150 days) and stop 550 days after the year end; the earnings surprise enters on the "
                          "quarter's known_date and stops after 200 days or at the next quarter."}
    if test == "E":
        return {"name": "economy", "label": "economy features (SBP policy statements, T-bill yield, reserves, rate sensitivity)",
                "features": economy.model_features(), "file": economy.OUTPUT_FILE, "marker": "econ_policy_rate",
                "timing": "Policy statements enter from the PSX session after their date, T-bill yields from the session "
                          "after the auction, weekly reserves seven days after the week end."}
    if test == "D":
        return {"name": "international", "label": "international features (stock exposures to world prices; world risk and news)",
                "features": international.model_features(), "file": international.OUTPUT_FILE, "marker": "intl_sp500_beta_250",
                "timing": "World prices enter only from the PSX session after their date; news windows end the day "
                          "before; monthly risk indices enter after their publication lag."}
    if test == "C2":
        return {"name": "announcement_text", "label": "announcement text scores (text model trained on market-reaction labels)",
                "features": announcement_text.model_features(), "file": announcement_text.OUTPUT_FILE,
                "marker": "ann_text_mean_90",
                "timing": "Announcements of year Y are scored by a text model fitted only on announcements whose "
                          "5-session reaction window ended by the last session of year Y-1; a stock's features on "
                          "date t use only announcements dated before t."}
    if test == "C":
        return {"name": "announcement", "label": "announcement features from PSX announcement titles",
                "features": announcements.model_features(), "file": announcements.OUTPUT_FILE, "marker": "ann_total_30",
                "timing": "Every announcement is used from the signal of the day PSX published it; counts are left "
                          "missing when an archive gap could hide announcements."}
    raise ValueError(f"Unknown test {test!r}")


def load(horizons: list[int], spec: dict) -> pd.DataFrame:
    processed = data_path("processed")
    cols = ["symbol", "date", "in_universe", *FEATURE_COLUMNS]
    for h in horizons:
        cols += [f"label_{h}", f"fwd_ret_{h}"]
    df = pd.read_parquet(processed / FEATURES_FILE, columns=list(dict.fromkeys(cols)))
    df["date"] = df["date"].astype("datetime64[ns]")
    parts = spec.get("files") or [(spec["file"], [*spec["features"], spec["marker"]])]
    for file, extra_cols in parts:
        extra = pd.read_parquet(processed / file, columns=list(dict.fromkeys(["symbol", "date", *extra_cols])))
        extra["date"] = extra["date"].astype("datetime64[ns]")
        df = df.merge(extra, on=["symbol", "date"], how="left")
    df = df[df["in_universe"].fillna(False).astype(bool)].reset_index(drop=True)
    # A row is covered when the marker column is known, or (no marker) any extra feature is.
    df["has_extra"] = df[spec["marker"]].notna() if spec["marker"] else df[spec["features"]].notna().any(axis=1)
    return df


def walk_forward(df: pd.DataFrame, cols: list[str], h: int, first_year: int, gap: int, params: dict) -> pd.DataFrame:
    label, fwd = f"label_{h}", f"fwd_ret_{h}"
    preds = []
    for fold in walk_forward_folds(df["date"], first_year, gap):
        train = df[(df["date"] <= fold.train_end) & df[label].notna()]
        test = df[(df["date"] >= fold.test_start) & (df["date"] <= fold.test_end)]
        model = lgb.LGBMClassifier(**params).fit(train[cols], train[label].astype(int))
        out = test[["date", "symbol", fwd, label, "has_extra"]].copy()
        out["prob"] = model.predict_proba(test[cols])[:, 1]
        out["fold"] = fold.year
        preds.append(out)
        log.info("[h=%d] %d features, test %d: %d train rows", h, len(cols), fold.year, len(train))
    return pd.concat(preds, ignore_index=True)


def compare(h: int, df: pd.DataFrame, model_cfg: dict, gate: dict, test: str, spec: dict) -> dict:
    label, fwd = f"label_{h}", f"fwd_ret_{h}"
    gap = max(model_cfg["walk_forward"]["embargo"], h + model_cfg["label"]["entry_delay"])
    first_year = model_cfg["walk_forward"]["first_test_year"]
    groups = {"A": FEATURE_COLUMNS, test: FEATURE_COLUMNS + spec["features"]}
    runs = {g: walk_forward(df, cols, h, first_year, gap, model_cfg["lightgbm"]) for g, cols in groups.items()}

    both = runs["A"][["date", "symbol", fwd, label, "has_extra", "fold"]].copy()
    for g in groups:
        both[f"prob_{g}"] = runs[g]["prob"].to_numpy()
    both.to_parquet(data_path("processed") / f"{spec['name']}_oos_h{h}.parquet", index=False)
    return score_oos(both, h, model_cfg, gate, test)


def score_oos(both: pd.DataFrame, h: int, model_cfg: dict, gate: dict, test: str) -> dict:
    """Metrics, per-year AUC, backtests and gate checks of prob_A vs prob_<test> on saved predictions."""
    label, fwd = f"label_{h}", f"fwd_ret_{h}"
    groups = ["A", test]
    scored = both[both[label].notna()]

    def metrics(frame: pd.DataFrame, g: str) -> dict:
        return classification_metrics(frame.assign(prob=frame[f"prob_{g}"]), label, fwd)

    overall = {g: metrics(scored, g) for g in groups}
    covered = {g: metrics(scored[scored["has_extra"]], g) for g in groups}
    years = []
    for year, part in scored.groupby("fold"):
        a, b = metrics(part, "A"), metrics(part, test)
        if a and b:
            years.append({"test_year": year, "rows": len(part), "share_covered": part["has_extra"].mean(),
                          "auc_A": a["auc"], f"auc_{test}": b["auc"], "auc_gain": b["auc"] - a["auc"]})
    years = pd.DataFrame(years)

    bt_cfg = model_cfg["backtest"]
    backtests = {g: summarize(backtest(both.assign(prob=both[f"prob_{g}"]), h, bt_cfg["top_k"], bt_cfg["cost_per_side"]), h)["strategy"]
                 for g in groups}
    gain = overall[test]["auc"] - overall["A"]["auc"]
    better_years = int((years["auc_gain"] > 0).sum())
    bt_better = (backtests[test]["cagr"] > backtests["A"]["cagr"]
                 and backtests[test]["max_drawdown"] >= backtests["A"]["max_drawdown"] - 0.05)
    checks = {
        f"AUC gain >= {gate['min_auc_gain']}": gain >= gate["min_auc_gain"],
        f"Better in >= {gate['min_years_better']} test years": better_years >= gate["min_years_better"],
        "Backtest CAGR higher, drawdown not more than 5 points worse": bool(bt_better),
    }
    return {"h": h, "test": test, "groups": list(groups), "overall": overall, "covered": covered, "years": years,
            "backtests": backtests, "gain": gain, "better_years": better_years, "n_years": len(years), "checks": checks,
            "passed": all(checks.values())}


def _fmt_metrics(res: dict, key: str) -> str:
    rows = []
    for g in res["groups"]:
        m = res[key][g]
        rows.append({"test": g, "auc": m["auc"], "rank_ic": m["rank_ic"], "top_decile_hit": m["top_decile_hit_rate"], "decile_spread": m["decile_spread"]})
    return pd.DataFrame(rows).to_markdown(index=False, floatfmt=".4f")


def write_report(results: list[dict], horizons: list[int], test: str, spec: dict, tries: list[dict]) -> None:
    lines = [
        f"# {spec['name'].capitalize()} experiment: Test A vs Test {test}",
        "",
        f"Generated {datetime.now():%Y-%m-%d %H:%M}. All numbers are out-of-sample walk-forward results "
        f"on identical rows. Test A = 43 technical and market features. Test {test} = A + {spec['label']} "
        f"({', '.join(spec['features'])}).",
        "",
        f"{spec['timing']} Live models are not changed by this experiment.",
        "",
    ]
    if tries:
        table = pd.DataFrame(tries)
        table.index = range(1, len(table) + 1)
        lines += ["## Tries against the gate so far", "", table.rename_axis("try").to_markdown(), ""]
    for r in results:
        lines += [f"## Horizon {r['h']} sessions", "",
                  f"**Gate: {'PASSED' if r['passed'] else 'NOT PASSED'}** (AUC gain {r['gain']:+.4f}; better in "
                  f"{r['better_years']} of {r['n_years']} test years)", ""]
        lines += [f"- {name}: {'yes' if ok else 'no'}" for name, ok in r["checks"].items()] + [""]
        lines += ["### All universe rows", "", _fmt_metrics(r, "overall"), "",
                  f"### Rows with {spec['name']} data only", "", _fmt_metrics(r, "covered"), "",
                  "### Per test year", "", r["years"].to_markdown(index=False, floatfmt=".4f"), "",
                  "### Backtest (top 10, 0.20% cost per side)", "",
                  pd.DataFrame(r["backtests"]).to_markdown(floatfmt=".4f"), ""]
    # One file per test and set of horizons, so separate runs do not overwrite each other.
    path = PROJECT_ROOT / "reports" / f"{spec['name']}_experiment_h{'_'.join(str(h) for h in horizons)}.md"
    path.write_text("\n".join(lines), encoding="utf-8")
    log.info("Wrote %s", path)


def run(horizons: list[int] | None = None, test: str = "B") -> list[dict]:
    cfg = load_config("fundamentals")["experiment"]
    model_cfg = load_config("model")
    horizons = horizons or cfg["horizons"]
    spec = test_spec(test)
    df = load(horizons, spec)
    log.info("Test %s rows: %d; covered: %.1f%%", test, len(df), 100 * df["has_extra"].mean())
    results = []
    for h in horizons:
        results.append(compare(h, df, model_cfg, cfg["gate"], test, spec))
        write_report(results, horizons, test, spec, cfg.get("tries", []))  # keep partial results if interrupted
        log.info("[h=%d] AUC A %.4f, %s %.4f, gate %s", h, results[-1]["overall"]["A"]["auc"], test,
                 results[-1]["overall"][test]["auc"], "passed" if results[-1]["passed"] else "not passed")
    return results


def main() -> None:
    parser = argparse.ArgumentParser(description="Compare the technical model with and without an extra feature group")
    parser.add_argument("--test", choices=["B", "B2", "B3", "C", "C2", "D", "E"], default="B", help="B = PSX page fundamentals, B2 = SBP fundamentals, B3 = SBP + banks + earnings surprise, C = announcements, C2 = announcement text scores, D = international, E = economy")
    parser.add_argument("--horizon", type=int, action="append", help="horizon in sessions (repeatable)")
    args = parser.parse_args()
    run(args.horizon, args.test)


if __name__ == "__main__":
    main()
