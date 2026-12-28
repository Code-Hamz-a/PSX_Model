"""Try 11 (Test AB3): does a fixed 50/50 blend of the technical and the fundamental model beat Test A?

Uses the saved out-of-sample walk-forward predictions of try 5 (Test B3), so no model is
retrained: blend = w * prob_B3 + (1 - w) * prob_A with w fixed in configs/fundamentals.yaml
(blend) before the run. Scoring, backtest and gate are those of every other try
(experiment.score_oos, experiment.gate). Nothing here changes the live models.

Usage::

    python -m psx_ai.fundamentals.blend
"""

from __future__ import annotations

import pandas as pd

from psx_ai.config import data_path, load_config
from psx_ai.fundamentals.experiment import score_oos, test_spec, write_report
from psx_ai.logging_utils import get_logger

log = get_logger(__name__)


def blended(both, source: str, weight: float, test: str):
    """Add prob_<test> = weight * prob_<source> + (1 - weight) * prob_A."""
    out = both.copy()
    out[f"prob_{test}"] = weight * out[f"prob_{source}"] + (1 - weight) * out["prob_A"]
    return out


def run() -> list[dict]:
    cfg = load_config("fundamentals")
    b, gate, model_cfg = cfg["blend"], cfg["experiment"]["gate"], load_config("model")
    source, test, w = b["source_test"], b["test"], b["blend_weight"]
    src = test_spec(source)
    spec = {"name": "blend", "features": src["features"],
            "label": f"{w:.0%} of the Test {source} model ({src['label']}) blended with {1 - w:.0%} of the Test A model, "
                     f"using try 5's saved out-of-sample predictions; no feature is added to a model and nothing is retrained",
            "timing": src["timing"]}
    results = []
    for h in b["horizons"]:
        both = pd.read_parquet(data_path("processed") / f"{src['name']}_oos_h{h}.parquet")
        res = score_oos(blended(both, source, w, test), h, model_cfg, gate, test)
        results.append(res)
        write_report(results, b["horizons"], test, spec, cfg["experiment"].get("tries", []))
        log.info("[h=%d] AUC A %.4f, %s %.4f (gain %+.4f, %d of %d years), gate %s", h, res["overall"]["A"]["auc"], test,
                 res["overall"][test]["auc"], res["gain"], res["better_years"], res["n_years"],
                 "passed" if res["passed"] else "not passed")
    return results


def main() -> None:
    run()


if __name__ == "__main__":
    main()
