"""Walk-forward evaluation of the live ensemble (50/50 LightGBM + deep learning).

Combines the out-of-sample predictions both models already produced on the same folds, so
no retraining is needed. Writes models/ensemble_h<h>/ for the Model Performance page.
Re-run after new LightGBM (`psx-train`) or deep learning (Colab) results.

Usage::

    psx-evaluate-ensemble
"""

from __future__ import annotations

import argparse
import json
from datetime import datetime
from pathlib import Path

import pandas as pd

from psx_ai.config import PROJECT_ROOT, data_path, load_config
from psx_ai.evaluation.backtest import backtest, summarize
from psx_ai.evaluation.walk_forward import classification_metrics
from psx_ai.logging_utils import get_logger
from psx_ai.models.train import save_evaluation

log = get_logger(__name__)


def ensemble_predictions(lgbm: pd.DataFrame, dl: pd.DataFrame, h: int) -> pd.DataFrame:
    """Average of the two models' probabilities on the rows both scored."""
    keys = ["date", "symbol"]
    both = lgbm.merge(dl[[*keys, "prob"]].rename(columns={"prob": "prob_dl"}), on=keys)
    return both.assign(prob=(both["prob"] + both["prob_dl"]) / 2).drop(columns="prob_dl")


# AI score bands (percentile of the ensemble probability among the day's liquid universe).
SCORE_BANDS = [0, 10, 20, 40, 60, 80, 90, 100]


def score_calibration(preds: pd.DataFrame, h: int) -> list[dict]:
    """Out-of-sample forward returns by AI score band: what stocks with a similar score
    actually returned over the horizon (2018 onward). Used for the dashboard's targets."""
    fwd = f"fwd_ret_{h}"
    p = preds.dropna(subset=[fwd]).copy()
    p["score"] = p.groupby("date")["prob"].rank(pct=True) * 100
    p["band"] = pd.cut(p["score"], SCORE_BANDS, include_lowest=True)
    out = []
    for band, g in p.groupby("band", observed=True):
        out.append({
            "score_min": float(band.left), "score_max": float(band.right),
            "mean_return": float(g[fwd].mean()), "median_return": float(g[fwd].median()),
            "hit_rate": float((g[fwd] > 0).mean()), "observations": int(len(g)),
        })
    return out


def evaluate_ensemble(models_dir: Path | None = None, processed: Path | None = None) -> dict[int, dict]:
    cfg = load_config("model")
    models_dir = models_dir or PROJECT_ROOT / "models"
    processed = processed or data_path("processed")
    dl_name, bt_cfg = cfg["live"]["dl_model"], cfg["backtest"]
    results = {}

    for h in cfg["label"]["horizons"]:
        label, fwd = f"label_{h}", f"fwd_ret_{h}"
        lgbm_file, dl_file = processed / f"oos_predictions_h{h}.parquet", models_dir / f"{dl_name}_h{h}" / "oos_predictions.parquet"
        if not lgbm_file.exists() or not dl_file.exists():
            log.warning("h=%d: missing %s or %s, skipping", h, lgbm_file.name, dl_file)
            continue
        preds = ensemble_predictions(pd.read_parquet(lgbm_file), pd.read_parquet(dl_file), h)

        lgbm_folds = {f["test_year"]: f for f in json.loads((models_dir / f"lgbm_h{h}" / "evaluation.json").read_text())["folds"]}
        folds = pd.DataFrame([
            {"test_year": y, "train_end": lgbm_folds.get(y, {}).get("train_end"),
             "train_rows": lgbm_folds.get(y, {}).get("train_rows"), "test_rows": int(g[label].notna().sum()),
             **classification_metrics(g[g[label].notna()], label, fwd)}
            for y, g in preds.groupby("fold")
        ])
        overall = classification_metrics(preds[preds[label].notna()], label, fwd)
        bt = backtest(preds, h, bt_cfg["top_k"], bt_cfg["cost_per_side"])
        summary = summarize(bt, h)

        directory = models_dir / f"ensemble_h{h}"
        directory.mkdir(parents=True, exist_ok=True)
        save_evaluation(directory, h, folds, overall, summary, bt, pd.DataFrame(columns=["feature", "gain"]))
        lgbm_meta = json.loads((models_dir / f"lgbm_h{h}" / "meta.json").read_text())
        dl_meta = json.loads((models_dir / f"{dl_name}_h{h}" / "meta.json").read_text())
        (directory / "meta.json").write_text(json.dumps({
            "model": "ensemble", "horizon": h, "components": ["lgbm", dl_name], "weights": [0.5, 0.5],
            "trained_at": datetime.now().isoformat(timespec="seconds"),
            "train_start": str(lgbm_meta["train_start"]),
            "train_end": f"LightGBM {lgbm_meta['train_end']}, {dl_name} {dl_meta['train_end']}",
            "train_rows": lgbm_meta["train_rows"],
        }, indent=2), encoding="utf-8")
        (directory / "calibration.json").write_text(json.dumps(score_calibration(preds, h), indent=1), encoding="utf-8")
        results[h] = {"overall": overall, "summary": summary}
        log.info("[h=%d] ensemble AUC %.4f, rank IC %.4f, CAGR %.1f%%", h, overall["auc"],
                 overall["rank_ic"], 100 * summary.loc["cagr", "strategy"])
    return results


def main() -> None:
    argparse.ArgumentParser(description="Evaluate the live LightGBM + DL ensemble").parse_args()
    evaluate_ensemble()


if __name__ == "__main__":
    main()
