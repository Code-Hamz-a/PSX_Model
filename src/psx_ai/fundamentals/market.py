"""Phase 6: market timing (Test M) and sector rotation (Test S) models.

Test M asks whether KSE-100 will be higher h sessions after entry; Test S asks which PSX sectors
will beat the median sector. Each compares a price-only model (A) with the same model plus world
and economy information (B), with the walk-forward, horizons, costs and gates declared in
configs/fundamentals.yaml (phase6) before the tests were run. Nothing here changes live models.

World and economy state comes from the Test D and Test E feature files (one value per date), so
it carries the same timing rules (data dated before the session; publication lags).

Output: reports/phase6_market_sector.md and data/processed/phase6_{market,sector}_oos_h{h}.parquet.
"""

from __future__ import annotations

from datetime import datetime

import lightgbm as lgb
import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score

from psx_ai.config import PROJECT_ROOT, data_path, load_config
from psx_ai.evaluation.walk_forward import walk_forward_folds
from psx_ai.features.build import FEATURES_FILE
from psx_ai.fundamentals import economy, international
from psx_ai.fundamentals.features import _ns
from psx_ai.logging_utils import get_logger

log = get_logger(__name__)

ENTRY_DELAY = 1
COST = 0.002  # per side


# ---------- shared inputs ----------

def price_features(level: pd.Series, prefix: str) -> pd.DataFrame:
    """Momentum, volatility, trend, RSI and drawdown of one price level series (date index)."""
    r = level.pct_change(fill_method=None)
    out = pd.DataFrame(index=level.index)
    for n in (1, 5, 20, 60, 120):
        out[f"{prefix}ret_{n}"] = level / level.shift(n) - 1
    out[f"{prefix}vol_20"] = r.rolling(20).std()
    out[f"{prefix}vol_60"] = r.rolling(60).std()
    out[f"{prefix}dist_sma_50"] = level / level.rolling(50).mean() - 1
    out[f"{prefix}dist_sma_200"] = level / level.rolling(200).mean() - 1
    gain, loss = r.clip(lower=0).rolling(14).mean(), (-r.clip(upper=0)).rolling(14).mean()
    out[f"{prefix}rsi_14"] = 100 - 100 / (1 + gain / loss.where(loss > 0))
    out[f"{prefix}dd_252"] = level / level.rolling(252, min_periods=60).max() - 1
    return out


def forward_return(level: pd.Series, h: int) -> pd.Series:
    return level.shift(-(ENTRY_DELAY + h)) / level.shift(-ENTRY_DELAY) - 1


def macro_state(dates: pd.Series, factors: dict[str, str]) -> pd.DataFrame:
    """World and economy state per date (Tests D and E state columns) + 20-session world returns."""
    processed = data_path("processed")
    intl_cols = list(load_config("fundamentals")["international"]["state"])
    econ_cols = [c for c in economy.model_features() if c not in ("econ_rate_sens", "econ_rate_impact")]
    parts = []
    for file, cols in [(international.OUTPUT_FILE, intl_cols), (economy.OUTPUT_FILE, econ_cols)]:
        f = _ns(pd.read_parquet(processed / file, columns=["date", *cols]), "date")
        parts.append(f.groupby("date")[cols].first())
    state = pd.concat(parts, axis=1)
    cal = pd.DataFrame({"date": pd.to_datetime(sorted(dates.unique())).astype("datetime64[ns]")})
    world = pd.read_parquet(international._external(international.WORLD_FILE), columns=["date", "close", "ticker"])
    for name, ticker in factors.items():
        lvl = pd.Series(international.before(cal["date"], world[world["ticker"] == ticker][["date", "close"]], "close"))
        cal[f"w_{name}_ret"] = lvl.pct_change(fill_method=None).to_numpy()
        cal[f"w_{name}_ret_20"] = (lvl / lvl.shift(20) - 1).to_numpy()
    cal = cal.set_index("date").join(state)
    return cal


# ---------- walk-forward and scoring ----------

def fit_predict(df: pd.DataFrame, cols: list[str], label: str, h: int, params: dict, first_year: int) -> pd.Series:
    prob = pd.Series(np.nan, index=df.index)
    for fold in walk_forward_folds(df["date"], first_year, h + ENTRY_DELAY):
        train = df[(df["date"] <= fold.train_end) & df[label].notna()]
        test = df[(df["date"] >= fold.test_start) & (df["date"] <= fold.test_end)]
        if train[label].nunique() < 2 or test.empty:
            continue
        model = lgb.LGBMClassifier(**params).fit(train[cols], train[label].astype(int))
        prob.loc[test.index] = model.predict_proba(test[cols])[:, 1]
    return prob


def auc(frame: pd.DataFrame, label: str, prob: str) -> float:
    f = frame.dropna(subset=[label, prob])
    return roc_auc_score(f[label].astype(int), f[prob]) if f[label].nunique() == 2 else np.nan


def summary(returns: pd.Series, h: int) -> dict:
    """CAGR, volatility and drawdown of non-overlapping h-session period returns."""
    r = returns.dropna()
    if r.empty:
        return {"cagr": np.nan, "max_drawdown": np.nan, "periods": 0}
    equity = (1 + r).cumprod()
    years = len(r) * h / 252
    return {"cagr": equity.iloc[-1] ** (1 / years) - 1, "max_drawdown": (equity / equity.cummax() - 1).min(),
            "ann_volatility": r.std() * np.sqrt(252 / h), "periods": len(r)}


def gate_checks(gain: float, better: int, bt: dict, gate: dict) -> dict:
    a, b = bt["A"], bt["B"]
    return {
        f"AUC gain >= {gate['min_auc_gain']}": gain >= gate["min_auc_gain"],
        f"Better in >= {gate['min_years_better']} test years": better >= gate["min_years_better"],
        "Backtest CAGR higher, drawdown not more than 5 points worse": bool(b["cagr"] > a["cagr"] and b["max_drawdown"] >= a["max_drawdown"] - 0.05),
    }


def yearly(df: pd.DataFrame, label: str) -> pd.DataFrame:
    rows = []
    for year, part in df.dropna(subset=["prob_A", "prob_B"]).groupby(df["date"].dt.year):
        a, b = auc(part, label, "prob_A"), auc(part, label, "prob_B")
        rows.append({"test_year": year, "rows": len(part), "auc_A": a, "auc_B": b, "auc_gain": b - a})
    return pd.DataFrame(rows)


# ---------- Test M: market timing ----------

def market_test(h: int, cfg: dict, macro: pd.DataFrame, kse: pd.Series, breadth: pd.Series, first_year: int) -> dict:
    base = price_features(kse, "m_").join(breadth.rename("m_breadth_50"))
    a_cols = list(base.columns)
    df = base.join(macro).reset_index().rename(columns={"index": "date"})
    # Daily world returns are only inputs for the sector betas; the market model uses the 20-session ones.
    b_cols = a_cols + [c for c in macro.columns if not (c.startswith("w_") and c.endswith("_ret"))]
    df["fwd"] = forward_return(kse, h).to_numpy()
    df["label"] = (df["fwd"] > 0).astype(float).where(df["fwd"].notna())
    df["prob_A"] = fit_predict(df, a_cols, "label", h, cfg["lightgbm"], first_year)
    df["prob_B"] = fit_predict(df, b_cols, "label", h, cfg["lightgbm"], first_year)
    test = df[df["prob_A"].notna()].copy()
    test.to_parquet(data_path("processed") / f"phase6_market_oos_h{h}.parquet", index=False)

    years = yearly(test, "label")
    periods = test.iloc[::h].dropna(subset=["fwd"])
    bt = {}
    for g in ("A", "B"):
        pos = (periods[f"prob_{g}"] > 0.5).astype(float)
        switches = pos.diff().abs().fillna(pos.iloc[0] if len(pos) else 0)
        bt[g] = summary(pos * periods["fwd"] - switches * COST, h)
    bt["buy_and_hold"] = summary(periods["fwd"] - np.r_[COST, np.zeros(len(periods) - 1)][: len(periods)], h)
    gain = auc(test, "label", "prob_B") - auc(test, "label", "prob_A")
    better = int((years["auc_gain"] > 0).sum())
    checks = gate_checks(gain, better, bt, cfg["gate_market"])
    return {"test": "M", "h": h, "auc_A": auc(test, "label", "prob_A"), "auc_B": auc(test, "label", "prob_B"),
            "share_up": test["label"].mean(), "gain": gain, "better": better, "n_years": len(years), "years": years,
            "backtest": bt, "checks": checks, "passed": all(checks.values()), "features_B": len(b_cols), "features_A": len(a_cols)}


# ---------- Test S: sector rotation ----------

def sector_panel(min_stocks: int) -> tuple[pd.DataFrame, pd.Series]:
    """Equal-weight daily returns of universe stocks per sector (sector-days with enough stocks)."""
    p = _ns(pd.read_parquet(data_path("processed") / FEATURES_FILE, columns=["symbol", "date", "sector_code", "ret_1", "in_universe"]), "date")
    p = p[p["in_universe"].fillna(False).astype(bool) & p["ret_1"].notna()]
    g = p.groupby(["sector_code", "date"])["ret_1"].agg(["mean", "size"]).reset_index()
    g = g[g["size"] >= min_stocks].rename(columns={"sector_code": "symbol", "mean": "ret_1", "size": "n_stocks"})
    mkt = p.groupby("date")["ret_1"].mean().rename("mkt_ret_1")
    return g.sort_values(["symbol", "date"]).reset_index(drop=True), mkt


def sector_test_data(cfg: dict, macro: pd.DataFrame) -> tuple[pd.DataFrame, list[str], list[str]]:
    panel, mkt = sector_panel(cfg["min_sector_stocks"])
    wide = panel.pivot(index="date", columns="symbol", values="ret_1")
    level = (1 + wide.fillna(0)).cumprod().where(wide.notna().cummax())
    feats = []
    for sector in wide.columns:
        f = price_features(level[sector], "s_")
        f["symbol"] = sector
        feats.append(f.reset_index().rename(columns={"index": "date"}))
    df = panel.merge(pd.concat(feats), on=["symbol", "date"], how="left")
    for n in (20, 60):
        df[f"s_rank_ret_{n}"] = df.groupby("date")[f"s_ret_{n}"].rank(pct=True)
    a_cols = [c for c in df.columns if c.startswith("s_")] + ["n_stocks"]

    df = df.merge(macro.reset_index().rename(columns={"index": "date"}), on="date", how="left")
    df = df.merge(mkt.reset_index(), on="date", how="left").sort_values(["symbol", "date"]).reset_index(drop=True)
    exp_cols = []
    for name in cfg["factors"]:
        beta = international.rolling_beta(df, f"w_{name}_ret", "ret_1", 250, 120)
        df[f"x_{name}_beta"] = beta
        df[f"x_{name}_impact"] = beta * df[f"w_{name}_ret_20"]
        exp_cols += [f"x_{name}_beta", f"x_{name}_impact"]
    ecfg = load_config("fundamentals")["economy"]
    statements = pd.read_parquet(data_path("processed") / economy.STATEMENTS_FILE)
    sens = economy.rate_sensitivity(df[["symbol", "date", "ret_1", "mkt_ret_1"]], statements[["date", "rate_change"]],
                                    ecfg["sens_events"], ecfg["sens_min_events"])
    m = pd.merge_asof(df[["symbol", "date"]].reset_index().sort_values("date"), _ns(sens, "known").sort_values("known"),
                      left_on="date", right_on="known", by="symbol", direction="backward").set_index("index").reindex(df.index)
    last_change = pd.Series(international.before(df["date"], statements[["date", "rate_change"]], "rate_change"), index=df.index)
    df["x_rate_sens"] = m["sens"]
    df["x_rate_impact"] = (m["sens"] * last_change).where(df["econ_days_since_mps"] <= ecfg["impact_days"], 0.0).where(m["sens"].notna())
    exp_cols += ["x_rate_sens", "x_rate_impact"]
    state_cols = [c for c in macro.columns if not (c.startswith("w_") and c.endswith("_ret"))]
    b_cols = a_cols + exp_cols + state_cols

    lvl_long = level.stack().rename("level").reset_index()
    df = df.merge(lvl_long, on=["date", "symbol"], how="left")
    return df, a_cols, b_cols


def sector_test(h: int, cfg: dict, df: pd.DataFrame, a_cols: list[str], b_cols: list[str], first_year: int) -> dict:
    df = df.copy()
    df["fwd"] = df.groupby("symbol")["level"].transform(lambda s: forward_return(s, h))
    df["label"] = (df["fwd"] > df.groupby("date")["fwd"].transform("median")).astype(float).where(df["fwd"].notna())
    df["prob_A"] = fit_predict(df, a_cols, "label", h, cfg["lightgbm"], first_year)
    df["prob_B"] = fit_predict(df, b_cols, "label", h, cfg["lightgbm"], first_year)
    test = df[df["prob_A"].notna()].copy()
    test[["date", "symbol", "fwd", "label", "prob_A", "prob_B"]].to_parquet(
        data_path("processed") / f"phase6_sector_oos_h{h}.parquet", index=False)

    years = yearly(test, "label")
    dates = sorted(test["date"].unique())[::h]
    bt = {}
    for g in ("A", "B"):
        rets, prev = [], set()
        for d in dates:
            day = test[(test["date"] == d) & test["fwd"].notna()]
            if day.empty:
                continue
            top = day.nlargest(cfg["top_sectors"], f"prob_{g}")
            names = set(top["symbol"])
            turnover = 1.0 if not prev else len(names - prev) / len(names)
            rets.append(top["fwd"].mean() - 2 * COST * turnover)
            prev = names
        bt[g] = summary(pd.Series(rets), h)
    eq = [test[(test["date"] == d) & test["fwd"].notna()]["fwd"].mean() for d in dates]
    bt["all_sectors_equal"] = summary(pd.Series(eq), h)
    gain = auc(test, "label", "prob_B") - auc(test, "label", "prob_A")
    better = int((years["auc_gain"] > 0).sum())
    checks = gate_checks(gain, better, bt, cfg["gate_sector"])
    return {"test": "S", "h": h, "auc_A": auc(test, "label", "prob_A"), "auc_B": auc(test, "label", "prob_B"),
            "n_sectors": test.groupby("date")["symbol"].nunique().median(), "gain": gain, "better": better,
            "n_years": len(years), "years": years, "backtest": bt, "checks": checks, "passed": all(checks.values()),
            "features_B": len(b_cols), "features_A": len(a_cols)}


# ---------- report ----------

def write_report(results: list[dict]) -> None:
    lines = ["# Phase 6: market timing (Test M) and sector rotation (Test S)", "",
             f"Generated {datetime.now():%Y-%m-%d %H:%M}. Out-of-sample walk-forward results (train on all years "
             "before the test year; gap = h + 1 sessions). A = price features only; B = A + world and economy "
             "information. Settings and gates in configs/fundamentals.yaml (phase6), fixed before running. "
             "Live models are not changed.", ""]
    for r in results:
        title = "Market timing (KSE-100 up over the horizon)" if r["test"] == "M" else "Sector rotation (sector beats the median sector)"
        lines += [f"## Test {r['test']}, horizon {r['h']} sessions: {title}", "",
                  f"**Gate: {'PASSED' if r['passed'] else 'NOT PASSED'}** (AUC A {r['auc_A']:.4f}, B {r['auc_B']:.4f}, "
                  f"gain {r['gain']:+.4f}; better in {r['better']} of {r['n_years']} test years; "
                  f"features A {r['features_A']}, B {r['features_B']})", ""]
        if r["test"] == "M":
            lines += [f"Share of test days with KSE-100 higher after {r['h']} sessions: {r['share_up']:.1%}.", ""]
        else:
            lines += [f"Median number of sectors per day: {r['n_sectors']:.0f}.", ""]
        lines += [f"- {k}: {'yes' if v else 'no'}" for k, v in r["checks"].items()] + [""]
        lines += ["### Per test year", "", r["years"].to_markdown(index=False, floatfmt=".4f"), "",
                  "### Backtest (non-overlapping periods, 0.20% cost per side)", "",
                  pd.DataFrame(r["backtest"]).to_markdown(floatfmt=".4f"), ""]
    path = PROJECT_ROOT / "reports" / "phase6_market_sector.md"
    path.write_text("\n".join(lines), encoding="utf-8")
    log.info("Wrote %s", path)


def run() -> list[dict]:
    cfg = load_config("fundamentals")["phase6"]
    first_year = load_config("model")["walk_forward"]["first_test_year"]
    processed = data_path("processed")
    idx = _ns(pd.read_parquet(processed / "indices_history.parquet"), "date")
    kse = idx[idx["index"] == "KSE100"].set_index("date")["value"].sort_index()
    breadth = _ns(pd.read_parquet(processed / FEATURES_FILE, columns=["date", "mkt_breadth_50"]), "date").groupby("date")["mkt_breadth_50"].first()
    macro = macro_state(pd.Series(kse.index), cfg["factors"])
    results = []
    for h in cfg["market_horizons"]:
        results.append(market_test(h, cfg, macro.reindex(kse.index), kse, breadth.reindex(kse.index), first_year))
        log.info("[M h=%d] AUC A %.4f, B %.4f, gate %s", h, results[-1]["auc_A"], results[-1]["auc_B"],
                 "passed" if results[-1]["passed"] else "not passed")
        write_report(results)
    sec, a_cols, b_cols = sector_test_data(cfg, macro)
    for h in cfg["sector_horizons"]:
        results.append(sector_test(h, cfg, sec, a_cols, b_cols, first_year))
        log.info("[S h=%d] AUC A %.4f, B %.4f, gate %s", h, results[-1]["auc_A"], results[-1]["auc_B"],
                 "passed" if results[-1]["passed"] else "not passed")
        write_report(results)
    return results


def main() -> None:
    run()


if __name__ == "__main__":
    main()
