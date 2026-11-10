"""International features (Test D): stock exposures to world prices, and world risk and news states.

Sources (downloaded by psx-download-external):
- data/external/world/prices_daily.parquet: Yahoo daily closes (oil, USD/PKR, gold, cotton, world
  stock indices, VIX);
- data/external/files/data_gpr_export.xls: Caldara-Iacoviello geopolitical risk index (monthly);
- data/external/files/All_Country_Data.xlsx: economic policy uncertainty, incl. Pakistan (monthly);
- data/external/gdelt/tone_volume_daily.parquet: daily tone and article count of Pakistan news by topic.

Timing: a PSX signal is computed after the close of day t. World series use only values dated
before t (US markets close after PSX), GDELT windows end the day before t, and monthly indices
enter only after the publication lag in configs/fundamentals.yaml (international).

Labels compare a stock with the median stock that day, so a world move reaches the model through
each stock's exposure to it: beta_250 is the beta of the stock's daily return on the factor's
return over the last 250 sessions; impact_20 is that beta times the factor's 20-session return.

Output: data/processed/international_features.parquet.
"""

from __future__ import annotations

import pandas as pd

from psx_ai.config import data_path, load_config
from psx_ai.features.build import FEATURES_FILE
from psx_ai.fundamentals.features import _ns
from psx_ai.logging_utils import get_logger

log = get_logger(__name__)

OUTPUT_FILE = "international_features.parquet"
WORLD_FILE = ("world", "prices_daily.parquet")
GPR_FILE = ("files", "data_gpr_export.xls")
EPU_FILE = ("files", "All_Country_Data.xlsx")
GDELT_FILE = ("gdelt", "tone_volume_daily.parquet")


def _external(parts: tuple[str, str]):
    return data_path("raw").parent / "external" / parts[0] / parts[1]


def before(calendar: pd.Series, series: pd.DataFrame, value: str, exact: bool = False) -> pd.Series:
    """Latest ``value`` dated before each calendar date (on or before it when ``exact``)."""
    left = pd.DataFrame({"date": pd.to_datetime(calendar).astype("datetime64[ns]")})
    right = _ns(series[["date", value]].dropna(), "date").sort_values("date")
    m = pd.merge_asof(left.reset_index().sort_values("date"), right, on="date", direction="backward",
                      allow_exact_matches=exact)
    return m.set_index("index")[value].reindex(left.index).to_numpy()


def monthly_available(frame: pd.DataFrame, value: str, lag_months: int) -> pd.DataFrame:
    """Monthly values (column 'month' = first day of the month) dated by when they can be used."""
    out = frame[["month", value]].dropna().copy()
    out["date"] = out["month"] + pd.DateOffset(months=lag_months)
    return out[["date", value]]


def rolling_beta(df: pd.DataFrame, x: str, y: str, window: int, min_periods: int) -> pd.Series:
    """Per-symbol rolling beta of y on x over rows where both are known (df sorted by symbol, date)."""
    valid = df[x].notna() & df[y].notna()
    tmp = pd.DataFrame({"symbol": df["symbol"], "x": df[x].where(valid), "y": df[y].where(valid)})
    tmp["xy"], tmp["xx"] = tmp["x"] * tmp["y"], tmp["x"] ** 2
    r = tmp.groupby("symbol")[["x", "y", "xy", "xx"]].rolling(window, min_periods=min_periods).mean()
    r = r.reset_index(level=0, drop=True).reindex(df.index)
    var = r["xx"] - r["x"] ** 2
    return ((r["xy"] - r["x"] * r["y"]) / var.where(var > 1e-12)).rename(f"beta_{x}")


def gdelt_states(calendar: pd.Series, gdelt: pd.DataFrame, window: int, baseline: int) -> dict[str, pd.Series]:
    """Tone means and the volume ratio over calendar windows ending the day before each date."""
    out = {}

    def daily(topic: str, measure: str) -> pd.Series:
        s = gdelt[(gdelt["topic"] == topic) & (gdelt["measure"] == measure)].set_index("date")["value"].sort_index()
        s.index = pd.to_datetime(s.index).astype("datetime64[ns]")
        return s.asfreq("D")

    def mean_over(s: pd.Series, days: int) -> pd.DataFrame:
        r = s.rolling(f"{days}D", min_periods=max(1, days // 2)).mean()
        return r.rename("v").reset_index().rename(columns={"index": "date"})

    for name, topic in [("security", "security"), ("india", "india"), ("economy", "economy")]:
        out[f"intl_gdelt_{name}_tone"] = before(calendar, mean_over(daily(topic, "tone"), window), "v")
    vol = daily("india", "volume")
    recent = before(calendar, mean_over(vol, window), "v")
    base = before(calendar, mean_over(vol, baseline), "v")
    out["intl_gdelt_india_volume"] = pd.Series(recent) / pd.Series(base).where(pd.Series(base) > 0)
    return out


def model_features(cfg: dict | None = None) -> list[str]:
    cfg = cfg or load_config("fundamentals")["international"]
    exposures = [f"intl_{f}_{k}" for f in cfg["factors"] for k in ("beta_250", "impact_20")]
    return exposures + list(cfg["state"])


def build_features() -> pd.DataFrame:
    cfg = load_config("fundamentals")["international"]
    processed = data_path("processed")
    panel = _ns(pd.read_parquet(processed / FEATURES_FILE, columns=["symbol", "date", "ret_1", "in_universe"]), "date")
    panel = panel.sort_values(["symbol", "date"]).reset_index(drop=True)
    cal = pd.DataFrame({"date": sorted(panel["date"].unique())})

    world = pd.read_parquet(_external(WORLD_FILE), columns=["date", "close", "ticker"])
    n = cfg["impact_sessions"]
    for name, ticker in cfg["factors"].items():
        s = world[world["ticker"] == ticker][["date", "close"]]
        level = pd.Series(before(cal["date"], s, "close"))
        cal[f"{name}_ret"] = level.pct_change(fill_method=None)
        cal[f"{name}_ret_{n}"] = level / level.shift(n) - 1
    vix = pd.Series(before(cal["date"], world[world["ticker"] == "^VIX"][["date", "close"]], "close"))
    cal["intl_vix"], cal["intl_vix_chg_5"] = vix, vix - vix.shift(5)

    gpr = pd.read_excel(_external(GPR_FILE))
    gpr["month"] = pd.to_datetime(gpr["month"])
    lag = cfg["monthly_lag_months"]
    cal["intl_gpr"] = before(cal["date"], monthly_available(gpr, "GPR", lag["gpr"]), "GPR", exact=True)
    cal["intl_gpr_india"] = before(cal["date"], monthly_available(gpr, "GPRC_IND", lag["gpr"]), "GPRC_IND", exact=True)

    epu = pd.read_excel(_external(EPU_FILE))
    epu = epu[pd.to_numeric(epu["Year"], errors="coerce").notna() & pd.to_numeric(epu["Month"], errors="coerce").notna()]
    epu["month"] = pd.to_datetime(dict(year=epu["Year"].astype(int), month=epu["Month"].astype(int), day=1))
    cal["intl_epu_pakistan"] = before(cal["date"], monthly_available(epu, "Pakistan", lag["epu_pakistan"]), "Pakistan", exact=True)

    gdelt = pd.read_parquet(_external(GDELT_FILE))
    for name, values in gdelt_states(cal["date"], gdelt, cfg["gdelt_window_days"], cfg["gdelt_baseline_days"]).items():
        cal[name] = pd.Series(values).to_numpy()

    df = panel.merge(cal, on="date", how="left")
    f = df[["symbol", "date"]].copy()
    for name in cfg["factors"]:
        beta = rolling_beta(df, f"{name}_ret", "ret_1", cfg["beta_window"], cfg["beta_min_sessions"])
        f[f"intl_{name}_beta_250"] = beta
        f[f"intl_{name}_impact_20"] = beta * df[f"{name}_ret_{n}"]
    for name in cfg["state"]:
        f[name] = df[name]

    path = processed / OUTPUT_FILE
    f.to_parquet(path, index=False)
    uni = df["in_universe"].fillna(False).astype(bool)
    log.info("Share of universe rows with each feature: %s",
             f.loc[uni, model_features(cfg)].notna().mean().round(2).to_dict())
    log.info("Wrote %s (%d rows)", path, len(f))
    return f


def main() -> None:
    build_features()


if __name__ == "__main__":
    main()
