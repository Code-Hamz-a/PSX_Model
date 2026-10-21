"""Latest-session predictions for the dashboard.

For each horizon, scores every stock in today's liquid universe:

    prob_lgbm_<h>   LightGBM probability
    prob_dl_<h>     deep learning (LSTM) probability, NaN if the DL model is not used
    prob_<h>        live probability: 50/50 average of the two (LightGBM alone as fallback)
    rank_<h>        percentile among today's universe (1.0 = strongest)
    signal_<h>      BUY (top 20%) / SELL (bottom 20%) / HOLD
    source          which models produced the signal

Outputs:
    data/processed/predictions_latest.parquet
    data/processed/prediction_log/<date>.parquet   one file per session, to measure live
                                                   performance later (true out-of-sample)

Usage::

    psx-predict
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

from psx_ai.config import PROJECT_ROOT, data_path, load_config
from psx_ai.features.build import FEATURES_FILE
from psx_ai.logging_utils import get_logger
from psx_ai.models import lgbm

log = get_logger(__name__)

BUY_RANK, SELL_RANK = 0.8, 0.2
def score_label(score: float) -> str:
    """Five-level label by AI score (percentile 0-100), with the same boundaries as the
    BUY (rank >= 0.8) and SELL (rank <= 0.2) signals."""
    if score >= 90:
        return "Strong Buy"
    if score >= BUY_RANK * 100:
        return "Buy"
    if score > SELL_RANK * 100:
        return "Hold"
    if score > 10:
        return "Sell"
    return "Strong Sell"


def load_calibration(models_dir: Path, h: int) -> list[dict]:
    """Score-band returns of the live model: the ensemble where it exists, else LightGBM."""
    for name in (f"ensemble_h{h}", f"lgbm_h{h}"):
        path = models_dir / name / "calibration.json"
        if path.exists():
            return json.loads(path.read_text(encoding="utf-8"))
    return []


def band_stats(score: float, calibration: list[dict]) -> dict | None:
    for band in calibration:
        if band["score_min"] <= score <= band["score_max"]:
            return band
    return None


def dl_model_status(models_dir: Path, name: str, as_of: pd.Timestamp, max_age_days: int) -> tuple[bool, str]:
    """Whether the deep learning model can be used today, and why (shown on the dashboard)."""
    model_file = models_dir / name / "model.pt"
    meta_files = sorted(models_dir.glob(f"{name}_h*/meta.json"))
    if not model_file.exists() or not meta_files:
        return False, f"{name} model not found"
    try:
        import torch  # noqa: F401
    except ImportError:
        return False, "PyTorch not installed"
    train_end = pd.Timestamp(json.loads(meta_files[0].read_text(encoding="utf-8"))["train_end"])
    age = (as_of - train_end).days
    if age > max_age_days:
        return False, f"{name} is {age} days old (limit {max_age_days}); retrain it on Colab"
    return True, f"{name} trained through {train_end.date()}"


def predict_latest(processed: Path | None = None, models_dir: Path | None = None) -> pd.DataFrame:
    cfg = load_config("model")
    processed = processed or data_path("processed")
    models_dir = models_dir or PROJECT_ROOT / "models"
    horizons, live = cfg["label"]["horizons"], cfg["live"]

    df = pd.read_parquet(processed / FEATURES_FILE)
    as_of = df["date"].max()
    today = df[(df["date"] == as_of) & df["in_universe"]]
    symbols = pd.read_parquet(processed / "symbols.parquet").set_index("symbol")

    out = today[["date", "symbol", "adj_close"]].rename(columns={"adj_close": "close"})
    out["company_name"] = out["symbol"].map(symbols["company_name"])
    out["sector"] = out["symbol"].map(symbols["sector"])

    use_dl, reason = dl_model_status(models_dir, live["dl_model"], as_of, live["max_age_days"])
    dl = None
    if use_dl:
        try:
            from psx_ai.dl.inference import predict_dl

            dl = predict_dl(df, today["symbol"].tolist(), as_of, models_dir / live["dl_model"] / "model.pt")
            dl = dl.set_index("symbol")
        except Exception as exc:  # never let the DL model break the daily signals
            use_dl, reason = False, f"{live['dl_model']} failed: {exc}"
    source = f"LightGBM + {live['dl_model']} ensemble ({reason})" if use_dl else f"LightGBM only ({reason})"
    log.info("Signal source: %s", source)

    for h in horizons:
        if not (models_dir / f"lgbm_h{h}" / "model.txt").exists():
            # A newly added horizon before its first training run: skip it, keep the rest.
            log.warning("h=%d: no trained model (run psx-train); skipping this horizon", h)
            continue
        model, meta = lgbm.load(models_dir / f"lgbm_h{h}")
        p_lgbm = pd.Series(lgbm.predict_proba(model, today), index=today.index)
        p_dl = (
            out["symbol"].map(dl[f"prob_{h}"]) if dl is not None and f"prob_{h}" in dl
            else pd.Series(np.nan, index=today.index)
        )
        # Average where both exist; LightGBM alone where the DL model has no prediction.
        prob = pd.concat([p_lgbm, p_dl], axis=1).mean(axis=1)
        rank = prob.rank(pct=True)
        out[f"prob_lgbm_{h}"] = p_lgbm
        out[f"prob_dl_{h}"] = p_dl
        out[f"prob_{h}"] = prob
        out[f"rank_{h}"] = rank
        out[f"signal_{h}"] = np.select([rank >= BUY_RANK, rank <= SELL_RANK], ["BUY", "SELL"], "HOLD")
        score = rank * 100
        out[f"score_{h}"] = score
        out[f"label_{h}"] = score.map(score_label)
        # Historical out-of-sample return of stocks in the same score band (not a forecast
        # of this stock's price): average return and share of positive outcomes.
        cal = load_calibration(models_dir, h)
        stats = score.map(lambda v: band_stats(v, cal))
        out[f"exp_return_{h}"] = stats.map(lambda b: b["mean_return"] if b else np.nan)
        out[f"exp_hit_{h}"] = stats.map(lambda b: b["hit_rate"] if b else np.nan)
        out[f"target_{h}"] = out["close"] * (1 + out[f"exp_return_{h}"])
        log.info("h=%d LightGBM trained through %s", h, meta["train_end"])
    out["source"] = source

    out.to_parquet(processed / "predictions_latest.parquet", index=False)
    log_dir = processed / "prediction_log"
    log_dir.mkdir(exist_ok=True)
    out.to_parquet(log_dir / f"{as_of:%Y-%m-%d}.parquet", index=False)
    log.info("Wrote predictions for %d stocks as of %s (+ prediction_log)", len(out), as_of.date())
    return out


def main() -> None:
    argparse.ArgumentParser(description="Predict for the latest session").parse_args()
    out = predict_latest()
    h = load_config("model")["label"]["horizons"][0]
    cols = ["symbol", "company_name", "close", f"prob_lgbm_{h}", f"prob_dl_{h}", f"prob_{h}", f"signal_{h}"]
    print(f"\n{out['source'].iloc[0]}")
    print(f"Top 10 by {h}-session outperformance probability ({out['date'].iloc[0].date()}):")
    print(out.nlargest(10, f"prob_{h}")[cols].round(3).to_string(index=False))


if __name__ == "__main__":
    main()
