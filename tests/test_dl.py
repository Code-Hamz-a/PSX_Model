import numpy as np
import pandas as pd
import pytest

torch = pytest.importorskip("torch")

from psx_ai.dl.data import SequenceData  # noqa: E402
from psx_ai.dl.models import build_model  # noqa: E402
from psx_ai.dl.trainer import TrainConfig, fit, masked_bce, predict, windows  # noqa: E402
from psx_ai.dl.train import split_train_val  # noqa: E402
from psx_ai.features.technical import FEATURE_COLUMNS  # noqa: E402

SEQ = 5


def _frame(n=40, symbols=("AAA", "BBB")):
    rng = np.random.default_rng(0)
    dates = pd.bdate_range("2024-01-01", periods=n)
    rows = []
    for s in symbols:
        for d in dates:
            rows.append({"date": d, "symbol": s, "in_universe": True,
                         **{c: rng.normal() for c in FEATURE_COLUMNS},
                         "label_5": float(rng.integers(0, 2)), "label_20": np.nan,
                         "fwd_ret_5": rng.normal(0, 0.02), "fwd_ret_20": np.nan})
    return pd.DataFrame(rows)


def test_windows_stay_inside_one_symbol():
    data = SequenceData(_frame(), [5, 20], SEQ)
    rows = data.rows(need_label=False)
    # The first SEQ-1 rows of each symbol cannot start a window.
    assert len(rows) == 2 * (40 - (SEQ - 1))
    sym = data.meta["symbol"].to_numpy()
    for r in rows:
        assert len(set(sym[r - SEQ + 1:r + 1])) == 1


def test_window_gather_matches_rows():
    X = torch.arange(20, dtype=torch.float32).reshape(10, 2)
    w = windows(X, torch.tensor([4, 9]), 3)
    assert w.shape == (2, 3, 2)
    assert torch.equal(w[0], X[2:5]) and torch.equal(w[1], X[7:10])


def test_normalization_uses_training_rows_only():
    data = SequenceData(_frame(), [5, 20], SEQ)
    tr = data.rows()[:10]
    X, norm = data.normalized(tr)
    assert np.allclose(X[tr].mean(axis=0), 0, atol=1e-5)
    assert np.abs(X).max() <= 5.0


def test_masked_bce_ignores_missing_labels():
    logits = torch.tensor([[0.0, 3.0]])
    full = masked_bce(logits, torch.tensor([[1.0, float("nan")]]))
    only_first = torch.nn.functional.binary_cross_entropy_with_logits(torch.tensor([0.0]), torch.tensor([1.0]))
    assert torch.isclose(full, only_first)


def test_split_train_val_leaves_gap():
    sessions = pd.bdate_range("2020-01-01", periods=600)
    inner_end, val_start = split_train_val(sessions, sessions[499], val_sessions=100, gap=25)
    assert sessions.get_loc(val_start) == 400
    assert sessions.get_loc(val_start) - sessions.get_loc(inner_end) == 26


@pytest.mark.parametrize("arch", ["lstm", "transformer"])
def test_fit_predict_and_resume(tmp_path, arch):
    data = SequenceData(_frame(), [5, 20], SEQ)
    rows = data.rows()
    X = torch.as_tensor(data.normalized(rows)[0])
    params = {"hidden": 8, "layers": 1, "d_model": 8, "heads": 2, "ff": 16, "dropout": 0.0}
    model = build_model(arch, data.n_features, 2, SEQ, params)
    ckpt = tmp_path / "ck.pt"

    cfg = TrainConfig(batch_size=16, max_epochs=1, patience=5)
    fit(model, X, data.labels, rows, rows, SEQ, cfg, ckpt)
    assert ckpt.exists()

    # Same checkpoint, more epochs: resumes at epoch 2 instead of starting over.
    cfg.max_epochs = 2
    history = fit(build_model(arch, data.n_features, 2, SEQ, params), X, data.labels, rows, rows, SEQ, cfg, ckpt)
    assert [h["epoch"] for h in history] == [1, 2]

    probs = predict(model, X, rows, SEQ)
    assert probs.shape == (len(rows), 2) and ((probs > 0) & (probs < 1)).all()
