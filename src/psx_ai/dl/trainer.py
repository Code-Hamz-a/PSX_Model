"""Training loop with early stopping and resumable checkpoints (Colab sessions can drop)."""

from __future__ import annotations

import copy
import time
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import torch
from sklearn.metrics import roc_auc_score
from torch import nn

from psx_ai.logging_utils import get_logger

log = get_logger(__name__)


@dataclass
class TrainConfig:
    batch_size: int = 1024
    lr: float = 1e-3
    weight_decay: float = 1e-4
    max_epochs: int = 15
    patience: int = 3
    seed: int = 42
    max_train_samples: int | None = None


def windows(X: torch.Tensor, rows: torch.Tensor, seq_len: int) -> torch.Tensor:
    """(batch, seq_len, features) windows ending at each row."""
    offsets = torch.arange(-seq_len + 1, 1, device=X.device)
    return X[rows[:, None] + offsets[None, :]]


def masked_bce(logits: torch.Tensor, y: torch.Tensor) -> torch.Tensor:
    """BCE over the horizons that have a label (labels are NaN near the end of the data)."""
    mask = ~torch.isnan(y)
    loss = nn.functional.binary_cross_entropy_with_logits(logits, torch.nan_to_num(y), reduction="none")
    return (loss * mask).sum() / mask.sum().clamp(min=1)


@torch.no_grad()
def predict(model: nn.Module, X: torch.Tensor, rows: np.ndarray, seq_len: int, batch: int = 4096) -> np.ndarray:
    model.eval()
    out = []
    for i in range(0, len(rows), batch):
        r = torch.as_tensor(rows[i:i + batch], device=X.device)
        with torch.autocast(X.device.type, enabled=X.device.type == "cuda"):
            out.append(torch.sigmoid(model(windows(X, r, seq_len)).float()).cpu().numpy())
    return np.concatenate(out) if out else np.empty((0, 0), np.float32)


def mean_auc(probs: np.ndarray, labels: np.ndarray) -> float:
    aucs = []
    for j in range(labels.shape[1]):
        m = ~np.isnan(labels[:, j])
        if m.sum() and len(np.unique(labels[m, j])) == 2:
            aucs.append(roc_auc_score(labels[m, j], probs[m, j]))
    return float(np.mean(aucs)) if aucs else float("nan")


def fit(
    model: nn.Module, X: torch.Tensor, labels: np.ndarray, train_rows: np.ndarray,
    val_rows: np.ndarray, seq_len: int, cfg: TrainConfig, ckpt_path: Path | None = None,
    monitor_rows: np.ndarray | None = None,
) -> list[dict]:
    """Train with early stopping on validation AUC; restores the best weights.

    If `ckpt_path` exists, training resumes from it. It is rewritten after every epoch.
    `monitor_rows` (e.g. the test year) are scored every epoch for the history only; they
    never influence training or model selection.
    """
    device = X.device
    y = torch.as_tensor(labels, device=device)
    opt = torch.optim.AdamW(model.parameters(), lr=cfg.lr, weight_decay=cfg.weight_decay)
    scaler = torch.amp.GradScaler(enabled=device.type == "cuda")
    state = {"epoch": 0, "best_auc": -np.inf, "best_state": None, "bad_epochs": 0, "history": []}

    if ckpt_path and ckpt_path.exists():
        ck = torch.load(ckpt_path, map_location=device, weights_only=False)
        model.load_state_dict(ck["model"])
        opt.load_state_dict(ck["optimizer"])
        state = ck["state"]
        log.info("Resumed from %s at epoch %d (best val AUC %.4f)", ckpt_path.name, state["epoch"], state["best_auc"])

    val_labels = labels[val_rows]
    for epoch in range(state["epoch"], cfg.max_epochs):
        if state["bad_epochs"] >= cfg.patience:
            break
        t0 = time.perf_counter()
        rng = np.random.default_rng(cfg.seed + epoch)
        rows = rng.permutation(train_rows)
        if cfg.max_train_samples:
            rows = rows[: cfg.max_train_samples]

        model.train()
        total, n = 0.0, 0
        for i in range(0, len(rows), cfg.batch_size):
            r = torch.as_tensor(rows[i:i + cfg.batch_size], device=device)
            with torch.autocast(device.type, enabled=device.type == "cuda"):
                logits = model(windows(X, r, seq_len))
            loss = masked_bce(logits.float(), y[r])
            opt.zero_grad(set_to_none=True)
            scaler.scale(loss).backward()
            scaler.unscale_(opt)
            nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            scaler.step(opt)
            scaler.update()
            total += loss.item() * len(r)
            n += len(r)

        val_auc = mean_auc(predict(model, X, val_rows, seq_len), val_labels)
        improved = val_auc > state["best_auc"]
        if improved:
            state["best_auc"] = val_auc
            state["best_state"] = copy.deepcopy({k: v.cpu() for k, v in model.state_dict().items()})
            state["bad_epochs"] = 0
        else:
            state["bad_epochs"] += 1
        state["epoch"] = epoch + 1
        record = {"epoch": epoch + 1, "train_loss": total / max(n, 1), "val_auc": val_auc}
        if monitor_rows is not None and len(monitor_rows):
            record["monitor_auc"] = mean_auc(predict(model, X, monitor_rows, seq_len), labels[monitor_rows])
        state["history"].append(record)
        log.info("epoch %d  loss %.4f  val AUC %.4f%s%s  (%.0fs)", epoch + 1, total / max(n, 1), val_auc,
                 f"  test AUC {record['monitor_auc']:.4f}" if "monitor_auc" in record else "",
                 "  *best*" if improved else "", time.perf_counter() - t0)

        if ckpt_path:
            ckpt_path.parent.mkdir(parents=True, exist_ok=True)
            tmp = ckpt_path.with_suffix(".tmp")
            torch.save({"model": model.state_dict(), "optimizer": opt.state_dict(), "state": state}, tmp)
            tmp.replace(ckpt_path)

    if state["best_state"] is not None:
        model.load_state_dict(state["best_state"])
    return state["history"]
