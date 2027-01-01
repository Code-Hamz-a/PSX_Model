"""Daily pipeline: download new PSX files, rebuild datasets and features, predict.

Run after the market closes (files appear on the PSX portal in the evening)::

    psx-daily               # incremental update, predictions, knowledge cards (~3 min)
    psx-daily --retrain     # weekly: + retrain LightGBM, re-evaluate the ensemble and
                            #   refresh company pages older than a week (~25 min)

The API picks up the new files automatically; just refresh the dashboard.
"""

from __future__ import annotations

import argparse
import time
from datetime import date, timedelta

from psx_ai.config import load_config
from psx_ai.data.build_dataset import build
from psx_ai.data.download import download_market_summaries
from psx_ai.features.build import build_features
from psx_ai.logging_utils import get_logger
from psx_ai.models.predict import predict_latest

log = get_logger("psx_ai.pipeline")

# Re-check the last few days: a file may have been published late.
LOOKBACK_DAYS = 10


def _update_indices() -> None:
    """Official index snapshot + rebuilt history. A PSX website hiccup must not stop the run."""
    from psx_ai.data import indices

    try:
        indices.update_official()
    except Exception as exc:
        log.warning("Index snapshot failed (%s); rebuilding history from stored snapshots", exc)
    indices.build_history()


def _update_news() -> None:
    """RSS business news. Feeds being down must not fail the daily run."""
    from psx_ai.news.feeds import update_news

    try:
        update_news()
    except Exception as exc:
        log.warning("News update failed: %s", exc)


def _live_check() -> None:
    """Live track record and data freshness warnings (Phase 8). Must not fail the daily run."""
    from psx_ai.evaluation.live import run

    try:
        run()
    except Exception as exc:
        log.warning("Live check failed: %s", exc)


def run_daily(retrain: bool = False) -> None:
    steps = [
        ("download", lambda: download_market_summaries(date.today() - timedelta(days=LOOKBACK_DAYS), date.today())),
        ("build dataset", build),
        ("build features", build_features),
        ("indices", _update_indices),
    ]
    from psx_ai.knowledge import build as knowledge

    if retrain:
        from psx_ai.models.ensemble import evaluate_ensemble
        from psx_ai.models.train import main as train_main  # heavy import, only when needed

        if load_config("model")["live"].get("history_horizons"):
            from psx_ai.data import history

            # 2003+ training file for those horizons, rebuilt with the new PSX sessions.
            steps.append(("history data", history.build))
        steps.append(("train", lambda: train_main([])))
        steps.append(("evaluate ensemble", evaluate_ensemble))
    steps.append(("predict", predict_latest))

    symbols = knowledge.active_symbols
    if retrain:
        # Weekly: refresh company pages older than a week, then re-parse.
        steps.append(("company pages", lambda: (
            knowledge.download_pages(symbols(), load_config("data")["psx"]["company_max_age_days"]),
            knowledge.parse_pages(symbols()),
        )))
    # News first: the knowledge cards list each company's recent news.
    steps.append(("news", _update_news))
    steps.append(("knowledge cards", lambda: knowledge.write_cards(symbols())))
    steps.append(("live check", _live_check))

    for name, step in steps:
        t0 = time.perf_counter()
        log.info("== %s ==", name)
        step()
        log.info("== %s done in %.0fs ==", name, time.perf_counter() - t0)


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the daily PSX AI pipeline")
    parser.add_argument("--retrain", action="store_true", help="also retrain the models")
    run_daily(parser.parse_args().retrain)


if __name__ == "__main__":
    main()
