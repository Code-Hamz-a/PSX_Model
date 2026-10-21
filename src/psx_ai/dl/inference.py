"""Live predictions with a trained deep learning model (CPU is enough).

The model file comes from Colab (`models/dl_<arch>/model.pt`): weights, architecture,
sequence length and the normalisation statistics of its training data.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from psx_ai.features.technical import FEATURE_COLUMNS


def predict_dl(features: pd.DataFrame, symbols: list[str], as_of: pd.Timestamp, model_file: Path) -> pd.DataFrame:
    """Probabilities per horizon for `symbols` on `as_of`.

    Returns columns: symbol, prob_<h> for each horizon the model predicts. Symbols without
    `seq_len` sessions of history are left out.
    """
    import torch

    from psx_ai.dl.data import SequenceData
    from psx_ai.dl.models import build_model
    from psx_ai.dl.trainer import predict

    ck = torch.load(model_file, map_location="cpu", weights_only=False)
    seq_len, horizons = ck["seq_len"], ck["horizons"]
    if len(ck["norm"]["mean"]) != len(FEATURE_COLUMNS):
        raise ValueError(
            f"Model expects {len(ck['norm']['mean'])} features, pipeline has {len(FEATURE_COLUMNS)}. "
            "Retrain the model on Colab."
        )

    # Only the last seq_len sessions are needed (the panel has a row for every session).
    sessions = np.sort(features["date"].unique())
    sessions = sessions[sessions <= np.datetime64(as_of)]
    recent = features[
        features["symbol"].isin(symbols) & features["date"].between(sessions[-seq_len], as_of)
    ]
    data = SequenceData(recent, horizons, seq_len)
    rows = np.flatnonzero((data.dates == np.datetime64(as_of)) & data.has_history)

    model = build_model(ck["arch"], len(FEATURE_COLUMNS), len(horizons), seq_len, ck["params"])
    model.load_state_dict(ck["state_dict"])
    probs = predict(model, torch.as_tensor(data.apply_norm(ck["norm"])), rows, seq_len)

    out = pd.DataFrame({"symbol": data.meta["symbol"].to_numpy()[rows]})
    for j, h in enumerate(horizons):
        out[f"prob_{h}"] = probs[:, j] if len(rows) else []
    return out
