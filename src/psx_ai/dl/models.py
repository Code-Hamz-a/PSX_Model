"""Sequence models. Input (batch, seq_len, n_features) -> one logit per horizon."""

from __future__ import annotations

import torch
from torch import nn


class LSTMNet(nn.Module):
    def __init__(self, n_features: int, n_outputs: int, hidden: int = 64, layers: int = 2,
                 dropout: float = 0.2, **_):
        super().__init__()
        self.inp = nn.Linear(n_features, hidden)
        self.lstm = nn.LSTM(hidden, hidden, layers, batch_first=True,
                            dropout=dropout if layers > 1 else 0.0)
        self.head = nn.Sequential(nn.LayerNorm(hidden), nn.Dropout(dropout), nn.Linear(hidden, n_outputs))

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        h, _ = self.lstm(torch.relu(self.inp(x)))
        return self.head(h[:, -1])


class TransformerNet(nn.Module):
    def __init__(self, n_features: int, n_outputs: int, seq_len: int, d_model: int = 64,
                 heads: int = 4, layers: int = 2, ff: int = 128, dropout: float = 0.1, **_):
        super().__init__()
        self.inp = nn.Linear(n_features, d_model)
        self.pos = nn.Parameter(torch.zeros(1, seq_len, d_model))
        nn.init.normal_(self.pos, std=0.02)
        layer = nn.TransformerEncoderLayer(d_model, heads, ff, dropout, batch_first=True, norm_first=True)
        self.encoder = nn.TransformerEncoder(layer, layers, enable_nested_tensor=False)
        self.head = nn.Sequential(nn.LayerNorm(d_model), nn.Linear(d_model, n_outputs))

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        z = self.encoder(self.inp(x) + self.pos)
        return self.head(z[:, -1])


ARCHITECTURES = {"lstm": LSTMNet, "transformer": TransformerNet}


def build_model(arch: str, n_features: int, n_outputs: int, seq_len: int, params: dict) -> nn.Module:
    return ARCHITECTURES[arch](n_features=n_features, n_outputs=n_outputs, seq_len=seq_len, **params)
