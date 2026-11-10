"""Bank features (Test B3) from SBP's "Financial Statements Analysis of Financial Sector".

The banks sheet (sheet "1") of each yearly publication gives five years per bank (2020-2024 in
the 2024 issue, 2021-2025 in the 2025 issue); for a bank-year found in both, the older issue is
kept. Bank names map to tickers by cleaned name (configs/fundamentals.yaml, phase3.banks); the
pairs are written to the build log so they can be checked by eye. Listed banks close their books
on 31 December. Each year enters from the day after the bank's annual result announcement, else
31 December + the annual lag, and stops being used sbp.max_age_days after the year end.

Output: data/processed/bank_items.parquet and bank_features.parquet.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from psx_ai.config import data_path, load_config
from psx_ai.features.build import FEATURES_FILE
from psx_ai.fundamentals import sbp
from psx_ai.fundamentals.features import _asof, _ns, market_cap, split_factor
from psx_ai.fundamentals.psx_pages import SHARES_FILE
from psx_ai.logging_utils import get_logger

log = get_logger(__name__)

BANK_DIR = Path("external") / "sbp" / "financial_sector"
BANK_FILES = ["Flag_A_FSA_F_2024.xlsx", "Flag_A_FSA_F_2025.xlsx"]  # oldest first
ITEMS_FILE = "bank_items.parquet"
OUTPUT_FILE = "bank_features.parquet"

# Item code -> start of the SBP label (each must match one row per bank).
ITEMS = {
    "equity": "A. Total equity",
    "assets": "C. Total assets",
    "deposits": "3. Deposits and other accounts",
    "gross_adv": "5. Gross advances",
    "npl": "6. Advances-non-performing",
    "provisions": "7. Provision against advances",
    "net_markup": "3. Net markup/interest income",
    "pat": "10. Profit/(loss) after taxation",
}


def item_code(label: str) -> str | None:
    label = str(label).strip()
    for code, start in ITEMS.items():
        if label == start or label.startswith(start + " ") or label.startswith(start + "/"):
            return code
    return None


def read_banks(path: Path) -> pd.DataFrame:
    """Long table (name, item, year, value) of the individual banks in one publication."""
    raw = pd.read_excel(path, sheet_name="1", header=3)
    raw = raw.rename(columns={c: str(c).strip() for c in raw.columns})
    years = [c for c in raw.columns if c.isdigit() or c.replace(".0", "").isdigit()]
    raw = raw.dropna(subset=["Bank Name"])
    groups = set(raw["Bank Type"].dropna()) | set(raw["Sector"].dropna())
    raw = raw[~raw["Bank Name"].isin(groups) & ~raw["Bank Name"].astype(str).str.endswith("Banks")].copy()
    raw["item"] = raw["Item Name"].map(item_code)
    raw = raw.dropna(subset=["item"])
    dup = raw.duplicated(["Bank Name", "item"], keep=False)
    if dup.any():
        raise ValueError(f"{path.name}: item labels match more than one row for some banks")
    long = raw.melt(id_vars=["Bank Name", "item"], value_vars=years, var_name="year", value_name="value")
    long["year"] = long["year"].map(lambda c: int(float(c)))
    long["value"] = pd.to_numeric(long["value"], errors="coerce")
    return long.dropna(subset=["value"]).rename(columns={"Bank Name": "name"})


def read_all(root: Path) -> pd.DataFrame:
    parts = [read_banks(root / f).assign(rank=i) for i, f in enumerate(BANK_FILES) if (root / f).exists()]
    long = pd.concat(parts, ignore_index=True).sort_values("rank", kind="stable")
    return long.drop_duplicates(["name", "item", "year"], keep="first")


def bank_mapping(long: pd.DataFrame, names: pd.DataFrame, min_score: float) -> pd.DataFrame:
    banks = long.drop_duplicates("name")[["name"]].assign(code=lambda x: x["name"])
    m = sbp.candidate_matches(banks, names, cutoff=min_score)
    m = m.sort_values(["how", "score"], ascending=False).drop_duplicates("symbol")
    for r in m.itertuples(index=False):
        log.info("Bank mapping: %-45s -> %-8s (%s, %.3f)", r.sbp_name, r.symbol, r.how, r.score)
    log.info("Banks mapped: %d of %d", len(m), len(banks))
    return m[["code", "symbol", "how", "score"]].rename(columns={"code": "name"})


def ratios(y: pd.DataFrame) -> pd.DataFrame:
    y = y.sort_values(["symbol", "year"]).copy()
    assets = y["assets"].where(y["assets"] > 0)
    y["bank_roe"] = y["pat"] / y["equity"].where(y["equity"] > 0)
    y["bank_roa"] = y["pat"] / assets
    y["bank_npl"] = y["npl"] / y["gross_adv"].where(y["gross_adv"] > 0)
    y["bank_coverage"] = y["provisions"] / y["npl"].where(y["npl"] > 0)
    y["bank_adr"] = y["gross_adv"] / y["deposits"].where(y["deposits"] > 0)
    y["bank_capital"] = y["equity"] / assets
    y["bank_nim"] = y["net_markup"] / assets
    g = y.groupby("symbol")
    consecutive = (y["year"] - g["year"].shift()) == 1
    prev = g["pat"].shift()
    y["bank_profit_growth"] = ((y["pat"] - prev) / prev.abs().where(prev != 0)).where(consecutive)
    return y


def build() -> pd.DataFrame:
    from psx_ai.fundamentals.announcements import ANNOUNCEMENTS_FILE

    cfg = load_config("fundamentals")
    processed = data_path("processed")
    long = read_all(data_path("raw").parent / BANK_DIR)
    mapping = bank_mapping(long, sbp.psx_names(data_path("raw") / "psx"), cfg["phase3"]["banks"]["min_score"])
    w = long.merge(mapping[["name", "symbol"]], on="name").pivot_table(index=["symbol", "year"], columns="item",
                                                                       values="value", aggfunc="first").reset_index()
    w.columns.name = None
    w["period_end"] = pd.to_datetime(w["year"].astype(str) + "-12-31").astype("datetime64[ns]")
    ann = _ns(pd.read_parquet(processed / ANNOUNCEMENTS_FILE), "date")
    w = sbp.assign_known_dates(w, sbp.annual_result_dates(ann), cfg["psx_pages"]["lag_days"]["annual"])
    w = ratios(w)
    w.to_parquet(processed / ITEMS_FILE, index=False)
    log.info("Bank-years: %d for %d banks; known dates: %s", len(w), w["symbol"].nunique(), w["date_source"].value_counts().to_dict())
    return w


def build_features() -> pd.DataFrame:
    cfg = load_config("fundamentals")
    names = list(cfg["phase3"]["banks"]["features"])
    processed = data_path("processed")
    years = pd.read_parquet(processed / ITEMS_FILE)
    panel = _ns(pd.read_parquet(processed / FEATURES_FILE, columns=["symbol", "date", "close", "in_universe"]), "date")
    factors = split_factor(pd.read_parquet(processed / "corporate_actions.parquet"))

    ratio_cols = [c for c in names if c not in ("bank_ey", "bank_bm")]
    cols = ["period_end", "pat", "equity", *ratio_cols]
    m = _asof(panel.reset_index(), sbp.latest_known(years), "known_date", cols).set_index("index").reindex(panel.index)
    fresh = (panel["date"] - m["period_end"]).dt.days <= cfg["sbp"]["max_age_days"]
    banks = panel["symbol"].isin(years["symbol"].unique())
    mcap = pd.Series(np.nan, index=panel.index)
    mcap[banks] = market_cap(panel[banks], pd.read_parquet(processed / SHARES_FILE), factors)
    mcap = mcap.where(mcap > 0)

    f = pd.DataFrame({"symbol": panel["symbol"], "date": panel["date"]}, index=panel.index)
    for c in ratio_cols:
        f[c] = m[c]
    f["bank_ey"] = m["pat"] / mcap
    f["bank_bm"] = m["equity"] / mcap
    f[names] = f[names].where(fresh, axis=0)
    uni = panel["in_universe"].fillna(False).astype(bool)
    for c in names:
        f[f"{c}_rank"] = f[c].where(uni).groupby(f["date"]).rank(pct=True)
    f.to_parquet(processed / OUTPUT_FILE, index=False)
    share = f.loc[uni & banks, "bank_roa"].notna().groupby(f.loc[uni & banks, "date"].dt.year).mean().round(2)
    log.info("Share of universe bank rows with bank data, by year: %s", share.to_dict())
    return f


def model_features() -> list[str]:
    return [f"{c}_rank" for c in load_config("fundamentals")["phase3"]["banks"]["features"]]


def main() -> None:
    build()
    build_features()


if __name__ == "__main__":
    main()
