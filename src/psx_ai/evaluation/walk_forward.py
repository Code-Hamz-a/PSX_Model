"""Walk-forward (expanding window) validation.

For each test year Y:
    train = every labelled row up to `gap` sessions before the first session of Y
    test  = every row in Y

The gap ensures no training label's holding window reaches into the test period.
Rows are shuffled never; the model only ever sees the past.
"""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass

import numpy as np
import pandas as pd
from sklearn.metrics import accuracy_score, log_loss, roc_auc_score

from psx_ai.models import lgbm


@dataclass
class Fold:
    year: int
    train_end: pd.Timestamp
    test_start: pd.Timestamp
    test_end: pd.Timestamp


def walk_forward_folds(dates: pd.Series, first_test_year: int, gap: int) -> Iterator[Fold]:
    sessions = pd.DatetimeIndex(np.sort(dates.unique()))
    for year in range(first_test_year, sessions[-1].year + 1):
        in_year = sessions[sessions.year == year]
        start_idx = sessions.get_loc(in_year[0])
        if start_idx - gap <= 0:
            continue
        yield Fold(year, sessions[start_idx - gap - 1], in_year[0], in_year[-1])


def run_walk_forward(
    df: pd.DataFrame, horizon: int, first_test_year: int, gap: int, params: dict,
    train_df: pd.DataFrame | None = None,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Return out-of-sample predictions and per-fold metrics.

    Folds and test rows always come from ``df``. With ``train_df`` (the 2003+ history file,
    Try 12), each fold trains on its universe rows up to the same train_end instead."""
    label, fwd = f"label_{horizon}", f"fwd_ret_{horizon}"
    uni = df[df["in_universe"]]
    train_uni = uni if train_df is None else train_df[train_df["in_universe"].fillna(False).astype(bool)]
    preds, metrics = [], []

    for fold in walk_forward_folds(uni["date"], first_test_year, gap):
        train = train_uni[(train_uni["date"] <= fold.train_end) & train_uni[label].notna()]
        test = uni[(uni["date"] >= fold.test_start) & (uni["date"] <= fold.test_end)]
        model = lgbm.fit(train, label, params)

        out = test[["date", "symbol", fwd, label]].copy()
        out["prob"] = lgbm.predict_proba(model, test)
        out["fold"] = fold.year
        preds.append(out)

        scored = out[out[label].notna()]
        metrics.append({
            "test_year": fold.year,
            "train_end": fold.train_end.date(),
            "train_rows": len(train),
            "test_rows": len(scored),
            **classification_metrics(scored, label, fwd),
        })

    return pd.concat(preds, ignore_index=True), pd.DataFrame(metrics)


def classification_metrics(scored: pd.DataFrame, label: str, fwd: str) -> dict:
    if scored.empty or scored[label].nunique() < 2:
        return {}
    y, p = scored[label].astype(int), scored["prob"]
    by_date = scored.groupby("date")

    def top_bottom(g: pd.DataFrame) -> pd.Series:
        q_hi, q_lo = g["prob"].quantile(0.9), g["prob"].quantile(0.1)
        return pd.Series({
            "top_hit": g.loc[g["prob"] >= q_hi, label].mean(),
            "spread": g.loc[g["prob"] >= q_hi, fwd].mean() - g.loc[g["prob"] <= q_lo, fwd].mean(),
        })

    tb = by_date[[label, fwd, "prob"]].apply(top_bottom)
    ic = by_date[["prob", fwd]].apply(lambda g: g["prob"].corr(g[fwd], method="spearman"))
    return {
        "auc": roc_auc_score(y, p),
        "accuracy": accuracy_score(y, p > 0.5),
        "log_loss": log_loss(y, p),
        "top_decile_hit_rate": tb["top_hit"].mean(),
        "decile_spread": tb["spread"].mean(),
        "rank_ic": ic.mean(),
    }
