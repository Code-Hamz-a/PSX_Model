import numpy as np
import pandas as pd
import pytest

from psx_ai.dl import fundamental_test as ft
from psx_ai.dl.data import SequenceData, dl_columns
from psx_ai.features.build import FEATURES_FILE
from psx_ai.features.technical import FEATURE_COLUMNS


def _processed(tmp_path):
    """Tiny features.parquet plus the three Test B3 files (two symbols, ten sessions)."""
    source, extra, _, _ = ft.spec()
    dates = pd.bdate_range("2024-01-01", periods=10)
    rng = np.random.default_rng(0)
    rows = [{"date": d, "symbol": s, "in_universe": True, **{c: rng.normal() for c in FEATURE_COLUMNS},
             "label_5": 1.0, "label_20": 0.0, "fwd_ret_5": 0.01, "fwd_ret_20": -0.01}
            for s in ("AAA", "BBB") for d in dates]
    pd.DataFrame(rows)[dl_columns([5, 20])].to_parquet(tmp_path / FEATURES_FILE)
    for file, cols in source["files"]:
        # Only AAA has fundamentals, and only from the 6th session.
        part = pd.DataFrame([{"date": d, "symbol": "AAA", **{c: 0.5 for c in cols}} for d in dates[5:]])
        part.to_parquet(tmp_path / file)
    return extra


def test_dataset_keeps_rows_and_flags_coverage(tmp_path):
    extra = _processed(tmp_path)
    df = ft.build_dataset(tmp_path)
    assert len(df) == 20 and set(extra) <= set(df.columns)
    aaa = df[df["symbol"] == "AAA"]
    assert aaa["has_sbp"].tolist() == [0.0] * 5 + [1.0] * 5
    assert df.loc[df["symbol"] == "BBB", ["has_sbp", "has_bank", "has_surprise"]].eq(0).all().all()
    assert df[extra].dtypes.eq("float32").all()


def test_feature_lists_differ_only_by_the_declared_columns():
    lists = ft.feature_lists()
    assert lists["A"] == FEATURE_COLUMNS
    added = lists["L"][len(FEATURE_COLUMNS):]
    assert lists["L"][:len(FEATURE_COLUMNS)] == FEATURE_COLUMNS
    assert len(added) == 23 + 3 and added[-3:] == ["has_sbp", "has_bank", "has_surprise"]


def test_sequence_data_uses_the_given_columns(tmp_path):
    _processed(tmp_path)
    df = ft.build_dataset(tmp_path)
    cols = ft.feature_lists()["L"]
    assert SequenceData(df, [5, 20], 3, cols).n_features == len(cols)
    assert SequenceData(df, [5, 20], 3).n_features == len(FEATURE_COLUMNS)  # live default unchanged


def _preds(prob_a, prob_l, years=(2024, 2025)):
    rng = np.random.default_rng(1)
    frames = {}
    for test, quality in (("A", prob_a), ("L", prob_l)):
        rows = []
        for y in years:
            for d in pd.bdate_range(f"{y}-01-01", periods=60):
                for i in range(30):
                    beat = float(i % 2)
                    rows.append({"date": d, "symbol": f"S{i}", "fold": y, "label_5": beat, "label_20": beat,
                                 "fwd_ret_5": 0.02 * beat - 0.01, "fwd_ret_20": 0.02 * beat - 0.01,
                                 "prob_5": 0.5 + quality * (beat - 0.5) + rng.normal(0, 0.1),
                                 "prob_20": 0.5 + quality * (beat - 0.5) + rng.normal(0, 0.1)})
        frames[test] = pd.DataFrame(rows)
    return frames


def test_gate_passes_only_when_l_is_clearly_better():
    gate = {"min_auc_gain": 0.005, "min_years_better": 2}
    bt = {"top_k": 5, "cost_per_side": 0.002}
    better = ft.compare(5, _preds(0.02, 0.2), gate, bt)
    assert better["gain"] > 0.005 and better["better_years"] == 2 and better["checks"][f"AUC gain >= 0.005"]
    same = ft.compare(5, _preds(0.1, 0.1), gate, bt)
    assert not same["passed"] and abs(same["gain"]) < 0.05
