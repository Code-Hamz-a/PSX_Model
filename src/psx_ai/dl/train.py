"""Walk-forward training of the deep learning models (run on a GPU, e.g. Google Colab).

Same folds, targets and backtest as the LightGBM baseline, so results are comparable.
One network predicts both horizons at once.

Outputs under --output-dir (default: project root):
    models/dl_{arch}/folds/{year}.parquet        out-of-sample predictions per test year
    models/dl_{arch}/checkpoints/                 per-epoch checkpoints (resume after disconnect)
    models/dl_{arch}/model.pt                     final model trained on all data
    models/dl_{arch}_h{h}/evaluation.json, meta.json   for the dashboard
    reports/model_comparison.md                   LightGBM vs deep learning vs ensemble

Usage::

    psx-train-dl --arch lstm --smoke     # quick end-to-end check (CPU is fine)
    psx-train-dl --arch lstm             # full run; re-run the same command to resume
    psx-train-dl --arch transformer

    # Experiment: does training longer help? 100 epochs, no early stopping, one test year.
    psx-train-dl --arch lstm --years 2025 --max-epochs 100 --patience 100 --tag epochs100 \
                 --track-test --skip-final
"""

from __future__ import annotations

import argparse
import json
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd
import torch

from psx_ai.config import PROJECT_ROOT, load_config
from psx_ai.dl.data import SequenceData
from psx_ai.dl.models import ARCHITECTURES, build_model
from psx_ai.dl.trainer import TrainConfig, fit, predict
from psx_ai.evaluation.backtest import backtest, summarize
from psx_ai.evaluation.walk_forward import classification_metrics, walk_forward_folds
from psx_ai.logging_utils import get_logger

log = get_logger(__name__)

DEFAULT_DATA = PROJECT_ROOT / "data" / "processed" / "dl_dataset.parquet"


def pick_device(name: str | None) -> torch.device:
    if name:
        return torch.device(name)
    return torch.device("cuda" if torch.cuda.is_available() else "cpu")


def split_train_val(sessions: pd.DatetimeIndex, train_end: pd.Timestamp, val_sessions: int, gap: int):
    """Last `val_sessions` sessions up to train_end validate; training stops `gap` before them."""
    end_idx = sessions.get_loc(train_end)
    val_start_idx = max(end_idx - val_sessions + 1, gap + 1)
    return sessions[val_start_idx - gap - 1], sessions[val_start_idx]


class Runner:
    def __init__(self, arch: str, data_path: Path, out_root: Path, smoke: bool, device: str | None,
                 overrides: dict | None = None, tag: str | None = None, track_test: bool = False,
                 feature_columns: list[str] | None = None):
        self.arch = arch
        self.cfg = load_config("dl")
        mcfg = load_config("model")
        self.mcfg = mcfg
        self.horizons = self.cfg["horizons"]
        self.gap = max(mcfg["walk_forward"]["embargo"], max(self.horizons) + mcfg["label"]["entry_delay"])
        self.seq_len = self.cfg["sequence_length"]
        self.device = pick_device(device)
        self.smoke = smoke

        train_cfg = dict(self.cfg["training"])
        if smoke:
            train_cfg.update(self.cfg["smoke"])
        train_cfg.update({k: v for k, v in (overrides or {}).items() if v is not None})
        self.train_cfg = TrainConfig(**train_cfg)
        self.track_test = track_test

        self.out_root = out_root
        # e.g. dl_lstm, dl_lstm_epochs100 (experiment), dl_lstm_smoke
        self.name = f"dl_{arch}" + (f"_{tag}" if tag else "") + ("_smoke" if smoke else "")
        self.run_dir = out_root / "models" / self.name
        log.info("Loading %s", data_path)
        self.data = SequenceData(pd.read_parquet(data_path), self.horizons, self.seq_len, feature_columns)
        self.sessions = pd.DatetimeIndex(np.sort(np.unique(self.data.dates)))
        log.info("Device %s, %d rows, %d features", self.device, len(self.data.dates), self.data.n_features)

    def _train(self, train_end: pd.Timestamp, ckpt: Path | None, monitor_rows: np.ndarray | None = None):
        inner_end, val_start = split_train_val(self.sessions, train_end, self.cfg["validation_sessions"], self.gap)
        tr = self.data.rows(end=inner_end)
        va = self.data.rows(start=val_start, end=train_end)
        X_np, norm = self.data.normalized(tr)
        X = torch.as_tensor(X_np, device=self.device)
        torch.manual_seed(self.train_cfg.seed)
        model = build_model(self.arch, self.data.n_features, len(self.horizons), self.seq_len,
                            self.cfg["architectures"][self.arch]).to(self.device)
        log.info("Train %d samples to %s, validate %d samples %s..%s", len(tr), inner_end.date(),
                 len(va), val_start.date(), train_end.date())
        history = fit(model, X, self.data.labels, tr, va, self.seq_len, self.train_cfg, ckpt, monitor_rows)
        return model, X, norm, history, len(tr)

    def run_folds(self, years: list[int] | None) -> pd.DataFrame:
        first = self.mcfg["walk_forward"]["first_test_year"]
        folds = list(walk_forward_folds(pd.Series(self.sessions), first, self.gap))
        if years:
            folds = [f for f in folds if f.year in years]
        if self.smoke:
            folds = folds[-1:]

        fold_dir = self.run_dir / "folds"
        fold_dir.mkdir(parents=True, exist_ok=True)
        for fold in folds:
            out_file = fold_dir / f"{fold.year}.parquet"
            if out_file.exists():
                log.info("Fold %d already done, skipping", fold.year)
                continue
            log.info("===== Fold %d (train to %s) =====", fold.year, fold.train_end.date())
            ckpt = self.run_dir / "checkpoints" / f"{fold.year}.pt"
            monitor = self.data.rows(start=fold.test_start, end=fold.test_end) if self.track_test else None
            model, X, _, history, n_train = self._train(fold.train_end, ckpt, monitor)
            (fold_dir / f"{fold.year}_history.json").write_text(json.dumps(history, indent=1), encoding="utf-8")
            if self.track_test:
                self._plot_history(history, fold.year)

            te = self.data.rows(start=fold.test_start, end=fold.test_end, need_label=False)
            probs = predict(model, X, te, self.seq_len)
            out = self.data.meta.iloc[te].copy()
            for j, h in enumerate(self.horizons):
                out[f"prob_{h}"] = probs[:, j]
            out["fold"] = fold.year
            out["train_end"] = fold.train_end
            out["train_rows"] = n_train
            out.to_parquet(out_file, index=False)
            ckpt.unlink(missing_ok=True)
            del X, model
            if self.device.type == "cuda":
                torch.cuda.empty_cache()

        files = sorted(fold_dir.glob("*.parquet"))
        return pd.concat([pd.read_parquet(f) for f in files], ignore_index=True) if files else pd.DataFrame()

    def _plot_history(self, history: list[dict], year: int) -> None:
        """Validation and test AUC per epoch: shows where more epochs stop helping."""
        import matplotlib

        matplotlib.use("Agg")
        import matplotlib.pyplot as plt

        h = pd.DataFrame(history)
        best = int(h.loc[h["val_auc"].idxmax(), "epoch"])
        fig, ax = plt.subplots(figsize=(9, 4))
        ax.plot(h["epoch"], h["val_auc"], label="Validation AUC (used for early stopping)")
        if "monitor_auc" in h:
            ax.plot(h["epoch"], h["monitor_auc"], label=f"Test {year} AUC (never used for training)")
        ax.axvline(best, color="grey", ls="--", label=f"Best validation epoch = {best}")
        ax.set_xlabel("Epoch")
        ax.set_ylabel("AUC")
        ax.set_title(f"{self.name}: AUC by epoch, test year {year}")
        ax.grid(alpha=0.3)
        ax.legend()
        fig.tight_layout()
        out = self.out_root / "reports" / "figures" / f"epochs_{self.name}_{year}.png"
        out.parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(out, dpi=120)
        plt.close(fig)
        log.info("Epoch curve: %s", out)

    def evaluate(self, preds: pd.DataFrame) -> dict[int, dict]:
        from psx_ai.models.train import save_evaluation

        bt_cfg = self.mcfg["backtest"]
        results = {}
        for h in self.horizons:
            label, fwd = f"label_{h}", f"fwd_ret_{h}"
            p = preds.rename(columns={f"prob_{h}": "prob"})
            scored = p[p[label].notna()]
            overall = classification_metrics(scored, label, fwd)
            folds = pd.DataFrame([
                {"test_year": y, "train_end": g["train_end"].iloc[0].date(), "train_rows": int(g["train_rows"].iloc[0]),
                 "test_rows": int(g[label].notna().sum()),
                 **classification_metrics(g[g[label].notna()], label, fwd)}
                for y, g in p.groupby("fold")
            ])
            bt = backtest(p, h, bt_cfg["top_k"], bt_cfg["cost_per_side"])
            summary = summarize(bt, h)
            directory = self.out_root / "models" / f"{self.name}_h{h}"
            directory.mkdir(parents=True, exist_ok=True)
            save_evaluation(directory, h, folds, overall, summary, bt, pd.DataFrame(columns=["feature", "gain"]))
            p[["date", "symbol", fwd, label, "prob", "fold"]].to_parquet(directory / "oos_predictions.parquet", index=False)
            results[h] = {"overall": overall, "summary": summary, "preds": p}
            log.info("[h=%d] AUC %.4f, rank IC %.4f, CAGR %.1f%%", h, overall["auc"], overall["rank_ic"],
                     100 * summary.loc["cagr", "strategy"])
        return results

    def train_final(self) -> dict:
        """Model on all labelled data, for live predictions."""
        last_labelled = pd.Timestamp(self.data.dates[self.data.rows()].max())
        log.info("===== Final model (data to %s) =====", last_labelled.date())
        ckpt = self.run_dir / "checkpoints" / "final.pt"
        model, _, norm, history, n_train = self._train(last_labelled, ckpt)
        torch.save({
            "arch": self.arch, "params": self.cfg["architectures"][self.arch], "seq_len": self.seq_len,
            "horizons": self.horizons, "norm": norm, "state_dict": model.state_dict(),
        }, self.run_dir / "model.pt")
        ckpt.unlink(missing_ok=True)
        return {"train_rows": n_train, "train_end": last_labelled.date(), "history": history}

    def write_meta(self, final: dict | None) -> None:
        for h in self.horizons:
            directory = self.out_root / "models" / f"{self.name}_h{h}"
            if final is None and (directory / "meta.json").exists():
                continue  # keep the metadata of the existing final model
            meta = {
                "model": self.name, "horizon": h, "trained_at": datetime.now().isoformat(timespec="seconds"),
                "device": str(self.device), "sequence_length": self.seq_len,
                "params": self.cfg["architectures"][self.arch], "training": vars(self.train_cfg),
                "train_start": str(pd.Timestamp(self.sessions[0]).date()),
                "train_end": str(final["train_end"]) if final else "n/a (no final model)",
                "train_rows": final["train_rows"] if final else 0,
            }
            (directory / "meta.json").write_text(json.dumps(meta, indent=2, default=str), encoding="utf-8")


def comparison_report(out_root: Path, arch_results: dict[str, dict[int, dict]], horizons: list[int],
                      tag: str | None = None) -> Path:
    """LightGBM vs deep learning vs a 50/50 ensemble, on the test years both have."""
    lines = ["# Model comparison (out-of-sample, walk-forward)", "",
             f"Generated {datetime.now():%Y-%m-%d %H:%M}. Ensemble = average of LightGBM and DL probabilities.", ""]
    for h in horizons:
        rows = {}
        lgbm_file = PROJECT_ROOT / "data" / "processed" / f"oos_predictions_h{h}.parquet"
        lgbm = pd.read_parquet(lgbm_file) if lgbm_file.exists() else None
        for arch, res in arch_results.items():
            dl = res[h]["preds"][["date", "symbol", "prob", f"label_{h}", f"fwd_ret_{h}", "fold"]]
            rows[f"DL {arch}"] = dl
            if lgbm is not None:
                both = dl.merge(lgbm[["date", "symbol", "prob"]].rename(columns={"prob": "prob_lgbm"}),
                                on=["date", "symbol"])
                rows["LightGBM (same rows)"] = both.assign(prob=both["prob_lgbm"])
                rows[f"Ensemble LightGBM + {arch}"] = both.assign(prob=(both["prob"] + both["prob_lgbm"]) / 2)
        table = []
        for name, p in rows.items():
            scored = p[p[f"label_{h}"].notna()]
            m = classification_metrics(scored, f"label_{h}", f"fwd_ret_{h}")
            s = summarize(backtest(p, h, 10, 0.002), h)
            table.append({"model": name, "auc": m["auc"], "rank_ic": m["rank_ic"],
                          "top_decile_hit": m["top_decile_hit_rate"], "cagr": s.loc["cagr", "strategy"],
                          "max_dd": s.loc["max_drawdown", "strategy"]})
        lines += [f"## Horizon {h} sessions", "", pd.DataFrame(table).to_markdown(index=False, floatfmt=".4f"), ""]
    path = out_root / "reports" / (f"model_comparison_{tag}.md" if tag else "model_comparison.md")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines), encoding="utf-8")
    return path


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Walk-forward training of deep learning models")
    parser.add_argument("--arch", choices=list(ARCHITECTURES), nargs="+", default=["lstm"])
    parser.add_argument("--data", type=Path, default=DEFAULT_DATA)
    parser.add_argument("--output-dir", type=Path, default=PROJECT_ROOT)
    parser.add_argument("--years", type=int, nargs="*", help="only these test years")
    parser.add_argument("--smoke", action="store_true", help="tiny run to check everything works")
    parser.add_argument("--skip-final", action="store_true", help="skip the final all-data model")
    parser.add_argument("--device", help="cuda / cpu (default: cuda if available)")
    parser.add_argument("--max-epochs", type=int, help="override configs/dl.yaml")
    parser.add_argument("--patience", type=int, help="override early-stopping patience")
    parser.add_argument("--tag", help="experiment name; results go to models/dl_<arch>_<tag>")
    parser.add_argument("--track-test", action="store_true",
                        help="log test-year AUC every epoch and plot it (analysis only)")
    args = parser.parse_args(argv)
    overrides = {"max_epochs": args.max_epochs, "patience": args.patience}

    results = {}
    for arch in args.arch:
        runner = Runner(arch, args.data, args.output_dir, args.smoke, args.device,
                        overrides, args.tag, args.track_test)
        preds = runner.run_folds(args.years)
        results[arch] = runner.evaluate(preds)
        final = None if (args.skip_final or args.smoke) else runner.train_final()
        runner.write_meta(final)
    report = comparison_report(args.output_dir, results, runner.horizons, args.tag)
    log.info("Done. Comparison report: %s", report)


if __name__ == "__main__":
    main()
