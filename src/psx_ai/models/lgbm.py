"""LightGBM baseline classifier: P(stock outperforms the universe over the horizon)."""

from __future__ import annotations

import json
from pathlib import Path

import lightgbm as lgb
import numpy as np
import pandas as pd

from psx_ai.features.technical import CATEGORICAL_FEATURES, FEATURE_COLUMNS


def to_matrix(df: pd.DataFrame) -> pd.DataFrame:
    """Feature matrix with categoricals encoded as integers (-1 = unknown)."""
    X = df[FEATURE_COLUMNS].copy()
    for col in CATEGORICAL_FEATURES:
        X[col] = pd.to_numeric(X[col], errors="coerce").fillna(-1).astype(int)
    return X


def fit(df: pd.DataFrame, label: str, params: dict) -> lgb.LGBMClassifier:
    model = lgb.LGBMClassifier(**params)
    model.fit(to_matrix(df), df[label].astype(int),
              categorical_feature=CATEGORICAL_FEATURES or "auto")
    return model


def predict_proba(model: lgb.LGBMClassifier | lgb.Booster, df: pd.DataFrame) -> np.ndarray:
    X = to_matrix(df)
    if isinstance(model, lgb.Booster):
        return model.predict(X)
    return model.predict_proba(X)[:, 1]


def feature_importance(model: lgb.LGBMClassifier) -> pd.DataFrame:
    gain = model.booster_.feature_importance(importance_type="gain")
    return (
        pd.DataFrame({"feature": FEATURE_COLUMNS, "gain": gain / gain.sum()})
        .sort_values("gain", ascending=False)
        .reset_index(drop=True)
    )


def save(model: lgb.LGBMClassifier, directory: Path, meta: dict) -> None:
    directory.mkdir(parents=True, exist_ok=True)
    model.booster_.save_model(str(directory / "model.txt"))
    (directory / "meta.json").write_text(json.dumps(meta, indent=2, default=str), encoding="utf-8")


def load(directory: Path) -> tuple[lgb.Booster, dict]:
    booster = lgb.Booster(model_file=str(directory / "model.txt"))
    meta = json.loads((directory / "meta.json").read_text(encoding="utf-8"))
    return booster, meta
