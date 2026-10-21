import json

import numpy as np
import pandas as pd
import pytest

from psx_ai.config import load_config
from psx_ai.features.technical import FEATURE_COLUMNS
from psx_ai.models import lgbm
from psx_ai.models.ensemble import ensemble_predictions
from psx_ai.models.predict import dl_model_status, predict_latest

AS_OF = pd.Timestamp("2026-04-30")
HORIZONS = load_config("model")["label"]["horizons"]


def _features(n_days=80, symbols=("AAA", "BBB", "CCC", "DDD")):
    rng = np.random.default_rng(1)
    dates = pd.bdate_range(end=AS_OF, periods=n_days)
    rows = []
    for s in symbols:
        for d in dates:
            rows.append({"date": d, "symbol": s, "in_universe": True, "adj_close": 100.0,
                         **{c: rng.normal() for c in FEATURE_COLUMNS},
                         **{f"label_{h}": float(rng.integers(0, 2)) for h in HORIZONS},
                         **{f"fwd_ret_{h}": 0.0 for h in HORIZONS}})
    return pd.DataFrame(rows)


@pytest.fixture
def env(tmp_path):
    processed, models = tmp_path / "processed", tmp_path / "models"
    processed.mkdir()
    feats = _features()
    feats.to_parquet(processed / "features.parquet")
    pd.DataFrame({"symbol": ["AAA", "BBB", "CCC", "DDD"], "company_name": list("abcd"),
                  "sector": ["S"] * 4}).to_parquet(processed / "symbols.parquet")
    params = {"objective": "binary", "n_estimators": 5, "min_child_samples": 5, "verbose": -1}
    for h in HORIZONS:
        model = lgbm.fit(feats, f"label_{h}", params)
        lgbm.save(model, models / f"lgbm_h{h}", {"train_end": "2026-04-01"})
    return processed, models


def _save_dl(models, train_end):
    torch = pytest.importorskip("torch")
    from psx_ai.dl.models import build_model

    params = {"hidden": 4, "layers": 1, "dropout": 0.0}
    model = build_model("lstm", len(FEATURE_COLUMNS), 2, 10, params)
    (models / "dl_lstm").mkdir(parents=True)
    torch.save({"arch": "lstm", "params": params, "seq_len": 10, "horizons": [5, 20],
                "norm": {"mean": [0.0] * len(FEATURE_COLUMNS), "std": [1.0] * len(FEATURE_COLUMNS)},
                "state_dict": model.state_dict()}, models / "dl_lstm" / "model.pt")
    for h in (5, 20):
        (models / f"dl_lstm_h{h}").mkdir()
        (models / f"dl_lstm_h{h}" / "meta.json").write_text(json.dumps({"train_end": train_end}))


def test_ensemble_is_average_on_common_rows():
    keys = {"date": pd.to_datetime(["2024-01-01"] * 2), "symbol": ["A", "B"]}
    lg = pd.DataFrame({**keys, "prob": [0.6, 0.4], "label_5": [1, 0], "fwd_ret_5": [0.1, -0.1], "fold": 2024})
    dl = pd.DataFrame({"date": pd.to_datetime(["2024-01-01"]), "symbol": ["A"], "prob": [0.8]})
    out = ensemble_predictions(lg, dl, 5)
    assert out["symbol"].tolist() == ["A"] and out["prob"].iloc[0] == pytest.approx(0.7)


def test_falls_back_to_lightgbm_without_dl_model(env):
    processed, models = env
    out = predict_latest(processed, models)
    assert out["source"].iloc[0].startswith("LightGBM only")
    assert np.allclose(out["prob_5"], out["prob_lgbm_5"])
    assert out["prob_dl_5"].isna().all()
    assert (processed / "prediction_log" / "2026-04-30.parquet").exists()


def test_uses_ensemble_with_fresh_dl_model(env):
    processed, models = env
    _save_dl(models, "2026-04-20")
    out = predict_latest(processed, models)
    assert "ensemble" in out["source"].iloc[0]
    assert out["prob_dl_5"].notna().all()
    assert np.allclose(out["prob_5"], (out["prob_lgbm_5"] + out["prob_dl_5"]) / 2)
    assert set(out["signal_5"]) <= {"BUY", "HOLD", "SELL"}


def test_stale_dl_model_is_not_used(env):
    processed, models = env
    _save_dl(models, "2025-12-01")  # ~150 days before AS_OF, limit is 60
    ok, reason = dl_model_status(models, "dl_lstm", AS_OF, 60)
    assert not ok and "days old" in reason
    out = predict_latest(processed, models)
    assert out["source"].iloc[0].startswith("LightGBM only")


@pytest.mark.parametrize("score, label", [
    (100, "Strong Buy"), (90, "Strong Buy"), (85, "Buy"), (80, "Buy"), (79.9, "Hold"), (50, "Hold"),
    (20.5, "Hold"), (20, "Sell"), (10.5, "Sell"), (10, "Strong Sell"), (0.7, "Strong Sell"),
])
def test_score_labels_match_buy_sell_thresholds(score, label):
    from psx_ai.models.predict import BUY_RANK, SELL_RANK, score_label
    assert score_label(score) == label
    # Same boundaries as the BUY / SELL signal.
    assert label.endswith("Buy") == (score >= BUY_RANK * 100)
    assert label.endswith("Sell") == (score <= SELL_RANK * 100)


def test_score_calibration_bands():
    from psx_ai.models.ensemble import score_calibration
    from psx_ai.models.predict import band_stats

    dates = pd.to_datetime(["2024-01-01"] * 10)
    preds = pd.DataFrame({"date": dates, "symbol": list("ABCDEFGHIJ"),
                          "prob": np.linspace(0.4, 0.6, 10), "fwd_ret_5": np.linspace(-0.05, 0.05, 10)})
    cal = score_calibration(preds, 5)
    assert cal[0]["score_min"] <= 10 and cal[-1]["score_max"] == 100
    top = band_stats(100, cal)
    assert top["mean_return"] == pytest.approx(0.05) and top["hit_rate"] == 1.0
    assert band_stats(5, cal)["mean_return"] < 0


def test_missing_horizon_model_is_skipped(env):
    import shutil

    processed, models = env
    shutil.rmtree(models / f"lgbm_h{HORIZONS[0]}")
    out = predict_latest(processed, models)
    assert f"prob_{HORIZONS[0]}" not in out
    assert f"prob_{HORIZONS[1]}" in out
