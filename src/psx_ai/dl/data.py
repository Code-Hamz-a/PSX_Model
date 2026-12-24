"""Sequence data for the deep learning models.

Rows stay in one flat (symbol, date)-sorted feature matrix; a sample is the window of the
`seq_len` rows ending at a given row, gathered on the fly. Windows never cross symbols and
only use rows up to the sample date, so there is no look-ahead.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from psx_ai.features.technical import FEATURE_COLUMNS

FEATURE_CLIP = 5.0


def dl_columns(horizons: list[int]) -> list[str]:
    return [
        "date", "symbol", "in_universe", *FEATURE_COLUMNS,
        *[f"label_{h}" for h in horizons], *[f"fwd_ret_{h}" for h in horizons],
    ]


def export_dl_dataset(features: pd.DataFrame, horizons: list[int]) -> pd.DataFrame:
    """Compact copy of features.parquet for upload: needed columns, float32, and only
    symbols that were ever in the liquid universe."""
    df = features[dl_columns(horizons)]
    df = df[df.groupby("symbol")["in_universe"].transform("any")].copy()
    floats = df.select_dtypes("float64").columns
    df[floats] = df[floats].astype("float32")
    return df.sort_values(["symbol", "date"]).reset_index(drop=True)


class SequenceData:
    def __init__(self, df: pd.DataFrame, horizons: list[int], seq_len: int, feature_columns: list[str] | None = None):
        """``feature_columns`` defaults to the 43 live features; experiments may pass more."""
        df = df.sort_values(["symbol", "date"]).reset_index(drop=True)
        self.horizons, self.seq_len = horizons, seq_len
        self.feature_columns = list(feature_columns or FEATURE_COLUMNS)
        self.dates = df["date"].to_numpy()
        self.raw = df[self.feature_columns].to_numpy(np.float32)
        self.labels = df[[f"label_{h}" for h in horizons]].to_numpy(np.float32, copy=True)
        self.in_universe = df["in_universe"].to_numpy(bool)
        self.has_history = df.groupby("symbol").cumcount().to_numpy() >= seq_len - 1
        self.meta = df[["date", "symbol", *[f"fwd_ret_{h}" for h in horizons],
                        *[f"label_{h}" for h in horizons]]]

    @property
    def n_features(self) -> int:
        return self.raw.shape[1]

    def rows(self, start=None, end=None, need_label: bool = True) -> np.ndarray:
        """Indices of sample rows: in the universe, with a full window, inside [start, end]."""
        m = self.in_universe & self.has_history
        if start is not None:
            m &= self.dates >= np.datetime64(start)
        if end is not None:
            m &= self.dates <= np.datetime64(end)
        if need_label:
            m &= ~np.isnan(self.labels).all(axis=1)
        return np.flatnonzero(m)

    def apply_norm(self, norm: dict) -> np.ndarray:
        """Standardise with saved statistics (inference with a trained model)."""
        mean = np.asarray(norm["mean"], np.float32)
        std = np.asarray(norm["std"], np.float32)
        X = np.clip((self.raw - mean) / std, -FEATURE_CLIP, FEATURE_CLIP)
        return np.nan_to_num(X, nan=0.0).astype(np.float32)

    def normalized(self, fit_rows: np.ndarray) -> tuple[np.ndarray, dict]:
        """Standardise with statistics from the training rows only, clip, fill NaN with 0."""
        sample = self.raw[fit_rows]
        mean = np.nanmean(sample, axis=0)
        std = np.nanstd(sample, axis=0)
        std = np.where(np.isfinite(std) & (std > 0), std, 1.0)
        mean = np.where(np.isfinite(mean), mean, 0.0)
        X = np.clip((self.raw - mean) / std, -FEATURE_CLIP, FEATURE_CLIP)
        X = np.nan_to_num(X, nan=0.0).astype(np.float32)
        return X, {"mean": mean.tolist(), "std": std.tolist()}
