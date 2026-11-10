"""Earnings surprise (Test B3) from PSX page quarterly profit, as first reported.

surprise = (profit this quarter - profit in the same quarter a year earlier) / std of that
year-on-year change over the company's previous ``window_quarters`` quarters (at least
``min_quarters``). It enters on the quarter's known_date (see psx_pages) and is used until the
next quarter is known, for at most ``max_age_days`` (configs/fundamentals.yaml, phase3.surprise).

Output: data/processed/surprise_features.parquet.
"""

from __future__ import annotations

import pandas as pd

from psx_ai.config import data_path, load_config
from psx_ai.features.build import FEATURES_FILE
from psx_ai.fundamentals.features import _asof, _ns, quarterly, standard_items
from psx_ai.fundamentals.psx_pages import VALUES_FILE
from psx_ai.logging_utils import get_logger

log = get_logger(__name__)

OUTPUT_FILE = "surprise_features.parquet"


def surprises(quarters: pd.DataFrame, window: int, min_quarters: int) -> pd.DataFrame:
    """Per symbol and quarter of profit: the standardised year-on-year change and its known_date."""
    q = quarters[quarters["item"] == "profit"].copy()
    q["p"] = q["fy"] * 4 + q["q"]
    q = q.sort_values(["symbol", "p"]).drop_duplicates(["symbol", "p"])
    q = q.set_index(["symbol", "p"])
    prior = q["value"].rename(lambda p: p + 4, level="p")  # value of the same quarter a year earlier
    q["change"] = q["value"] - prior.reindex(q.index)
    q = q.reset_index()
    # Std of earlier changes only, over the last `window` quarters that exist (gaps not filled).
    q["sd"] = q.groupby("symbol")["change"].transform(lambda s: s.shift().rolling(window, min_periods=min_quarters).std())
    q["surprise"] = q["change"] / q["sd"].where(q["sd"] > 0)
    return q[["symbol", "p", "known_date", "surprise"]].dropna(subset=["surprise", "known_date"])


def build_features() -> pd.DataFrame:
    cfg = load_config("fundamentals")
    s_cfg, p_cfg = cfg["phase3"]["surprise"], cfg["psx_pages"]
    processed = data_path("processed")
    values = pd.read_parquet(processed / VALUES_FILE)
    q = surprises(quarterly(standard_items(values, p_cfg["revenue_items"], p_cfg["profit_item"])),
                  s_cfg["window_quarters"], s_cfg["min_quarters"])
    # Never step back to an older quarter that became known later.
    q = q.sort_values(["symbol", "known_date", "p"])
    q = q[q["p"] == q.groupby("symbol")["p"].cummax()].drop_duplicates(["symbol", "known_date"], keep="last")

    panel = _ns(pd.read_parquet(processed / FEATURES_FILE, columns=["symbol", "date", "in_universe"]), "date")
    m = _asof(panel.reset_index(), q.assign(known=q["known_date"]), "known_date", ["surprise", "known"])
    m = m.set_index("index").reindex(panel.index)
    fresh = (panel["date"] - pd.to_datetime(m["known"])).dt.days <= s_cfg["max_age_days"]
    f = pd.DataFrame({"symbol": panel["symbol"], "date": panel["date"]}, index=panel.index)
    f["earn_surprise"] = m["surprise"].where(fresh)
    uni = panel["in_universe"].fillna(False).astype(bool)
    f["earn_surprise_rank"] = f["earn_surprise"].where(uni).groupby(f["date"]).rank(pct=True)
    f.to_parquet(processed / OUTPUT_FILE, index=False)
    share = f.loc[uni, "earn_surprise"].notna().groupby(f.loc[uni, "date"].dt.year).mean().round(2)
    log.info("Share of universe rows with an earnings surprise, by year: %s", share.to_dict())
    return f


def model_features() -> list[str]:
    return ["earn_surprise_rank"]


def main() -> None:
    build_features()


if __name__ == "__main__":
    main()
