"""Train the LightGBM baseline: walk-forward evaluation, backtest, final model, report.

Outputs per horizon h:
    models/lgbm_h{h}/model.txt, meta.json    final model trained on all labelled data
    data/processed/oos_predictions_h{h}.parquet
    reports/figures/equity_h{h}.png
    reports/model_baseline.md                (all horizons)

Usage::

    psx-train                 # all horizons in configs/model.yaml
    psx-train --horizon 5
"""

from __future__ import annotations

import argparse
import json
from datetime import datetime

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

from psx_ai.config import PROJECT_ROOT, data_path, load_config  # noqa: E402
from psx_ai.evaluation.backtest import backtest, summarize  # noqa: E402
from psx_ai.evaluation.walk_forward import classification_metrics, run_walk_forward  # noqa: E402
from psx_ai.features.build import FEATURES_FILE  # noqa: E402
from psx_ai.logging_utils import get_logger  # noqa: E402
from psx_ai.models import lgbm  # noqa: E402

log = get_logger(__name__)

MODELS_DIR = PROJECT_ROOT / "models"
REPORTS_DIR = PROJECT_ROOT / "reports"


def train_horizon(df: pd.DataFrame, h: int, cfg: dict, hist: pd.DataFrame | None = None) -> dict:
    """With ``hist`` (the 2003+ history file), the model trains on it; folds, test rows and
    today's predictions still use ``df``, the live features (as in Try 12)."""
    label = f"label_{h}"
    wf, lgb_params, bt_cfg = cfg["walk_forward"], cfg["lightgbm"], cfg["backtest"]
    gap = max(wf["embargo"], h + cfg["label"]["entry_delay"])
    source = df if hist is None else hist

    log.info("[h=%d] walk-forward from %d, gap %d sessions, training data from %s", h,
             wf["first_test_year"], gap, "the live file" if hist is None else "the 2003+ history file")
    preds, folds = run_walk_forward(df, h, wf["first_test_year"], gap, lgb_params, train_df=hist)
    preds.to_parquet(data_path("processed") / f"oos_predictions_h{h}.parquet", index=False)

    scored = preds[preds[label].notna()]
    overall = classification_metrics(scored, label, f"fwd_ret_{h}")
    bt = backtest(preds, h, bt_cfg["top_k"], bt_cfg["cost_per_side"])
    summary = summarize(bt, h)
    _plot_equity(bt, h)

    log.info("[h=%d] training final model on all labelled data", h)
    train = source[source["in_universe"].fillna(False).astype(bool) & source[label].notna()]
    model = lgbm.fit(train, label, lgb_params)
    importance = lgbm.feature_importance(model)
    lgbm.save(model, MODELS_DIR / f"lgbm_h{h}", {
        "horizon": h,
        "entry_delay": cfg["label"]["entry_delay"],
        "trained_at": datetime.now().isoformat(timespec="seconds"),
        "train_rows": len(train),
        "train_start": train["date"].min().date(),
        "train_end": train["date"].max().date(),
        "train_data": "history (ksestocks 2003-2013 + PSX files)" if hist is not None else "PSX files",
        "params": lgb_params,
        "walk_forward_overall": overall,
    })
    save_evaluation(MODELS_DIR / f"lgbm_h{h}", h, folds, overall, summary, bt, importance)
    from psx_ai.models.ensemble import score_calibration

    (MODELS_DIR / f"lgbm_h{h}" / "calibration.json").write_text(
        json.dumps(score_calibration(preds, h), indent=1), encoding="utf-8")
    log.info("[h=%d] AUC %.4f, rank IC %.4f", h, overall["auc"], overall["rank_ic"])
    return {"folds": folds, "overall": overall, "summary": summary, "importance": importance}


def save_evaluation(directory, h, folds, overall, summary, bt, importance) -> None:
    """Machine-readable evaluation for the dashboard's Model Performance page."""
    equity = bt.assign(
        strategy=(1 + bt["strategy"]).cumprod(), benchmark=(1 + bt["benchmark"]).cumprod()
    )
    payload = {
        "horizon": h,
        "overall": {k: float(v) for k, v in overall.items()},
        "folds": json.loads(folds.to_json(orient="records", date_format="iso")),
        "backtest_summary": json.loads(summary.to_json()),
        "equity_curve": json.loads(
            equity[["date", "strategy", "benchmark"]].to_json(orient="records", date_format="iso")
        ),
        "feature_importance": importance.head(20).to_dict(orient="records"),
    }
    (directory / "evaluation.json").write_text(json.dumps(payload, indent=1), encoding="utf-8")


def _plot_equity(bt: pd.DataFrame, h: int) -> None:
    fig_dir = REPORTS_DIR / "figures"
    fig_dir.mkdir(parents=True, exist_ok=True)
    fig, ax = plt.subplots(figsize=(9, 4))
    for col, label in [("strategy", f"Model top picks (after costs)"), ("benchmark", "Equal-weight universe")]:
        ax.plot(bt["date"], (1 + bt[col]).cumprod(), label=label)
    ax.set_yscale("log")
    ax.set_title(f"Walk-forward backtest, {h}-session horizon (out-of-sample)")
    ax.set_ylabel("Growth of 1 PKR (log scale)")
    ax.grid(alpha=0.3)
    ax.legend()
    fig.tight_layout()
    fig.savefig(fig_dir / f"equity_h{h}.png", dpi=120)
    plt.close(fig)


def _fmt(df: pd.DataFrame) -> str:
    return df.to_markdown(floatfmt=".4f")


def write_report(results: dict[int, dict], cfg: dict, name: str = "model_baseline.md") -> None:
    bt = cfg["backtest"]
    lines = [
        "# LightGBM Baseline: Walk-Forward Results",
        "",
        f"Generated {datetime.now():%Y-%m-%d %H:%M}. All numbers are **out-of-sample**: each year",
        "is predicted by a model trained only on earlier years.",
        "",
        "- Target: does the stock beat the median stock of the liquid universe over the horizon",
        f"  (entry at the close one session after the signal). Base rate = 50%.",
        f"- Universe: top {cfg['universe']['top_n']} stocks by 60-session median traded value.",
        f"- Backtest: top {bt['top_k']} picks, equal weight, rebalanced every horizon,",
        f"  {bt['cost_per_side']:.2%} cost per side, taxes excluded.",
        "",
        "How to read: AUC 0.50 = coin flip. For daily stock data, 0.52-0.56 is typical of a",
        "real but modest edge. Rank IC above ~0.03 is useful.",
        "",
        "Leakage checks (see tests/ and docs): labels shuffled within each date give AUC ~0.50;",
        "features recomputed on data truncated at a cutoff date are identical to the full build.",
        "",
        "**Caveats before trusting the backtest:**",
        "- Trades are assumed to fill at the official close with no market impact. Many PSX",
        "  stocks are thin; real fills will be worse, especially for low-priced stocks.",
        "- Capital gains tax and dividend withholding tax are not modelled.",
        "- Stocks delisted inside a holding window are dropped (no exit price), which",
        "  slightly flatters both strategy and benchmark.",
        "- The benchmark is the equal-weight liquid universe, not the KSE-100.",
        "",
    ]
    for h, r in results.items():
        overall = pd.DataFrame([r["overall"]]).T.rename(columns={0: "value"})
        folds = r["folds"].set_index("test_year")
        lines += [
            f"## Horizon {h} sessions",
            "",
            "### Overall (all test years)",
            "",
            _fmt(overall),
            "",
            "### Per test year",
            "",
            _fmt(folds),
            "",
            "### Backtest",
            "",
            _fmt(r["summary"]),
            "",
            f"![equity curve](figures/equity_h{h}.png)",
            "",
            "### Top features (final model, share of total gain)",
            "",
            r["importance"].head(15).to_markdown(index=False, floatfmt=".3f"),
            "",
        ]
    (REPORTS_DIR / name).write_text("\n".join(lines), encoding="utf-8")


def main(argv: list[str] | None = None) -> None:
    cfg = load_config("model")
    parser = argparse.ArgumentParser(description="Train and evaluate the LightGBM baseline")
    parser.add_argument("--horizon", type=int, choices=cfg["label"]["horizons"])
    args = parser.parse_args(argv)
    horizons = [args.horizon] if args.horizon else cfg["label"]["horizons"]

    df = pd.read_parquet(data_path("processed") / FEATURES_FILE)
    history_horizons = set(cfg["live"].get("history_horizons", []))
    hist = None
    if history_horizons & set(horizons):
        from psx_ai.data.history import history_dir

        hist = pd.read_parquet(history_dir() / FEATURES_FILE)
        if hist["date"].max() != df["date"].max():
            raise ValueError(f"history file ends {hist['date'].max().date()}, live file "
                             f"{df['date'].max().date()}: rebuild it (python -m psx_ai.data.history)")
    results = {h: train_horizon(df, h, cfg, hist if h in history_horizons else None) for h in horizons}
    # Training only some horizons must not replace the report of all of them.
    name = "model_baseline.md" if set(horizons) == set(cfg["label"]["horizons"]) else \
        f"model_baseline_h{'_'.join(map(str, horizons))}.md"
    write_report(results, cfg, name)
    log.info("Report: %s", REPORTS_DIR / name)


if __name__ == "__main__":
    main()
