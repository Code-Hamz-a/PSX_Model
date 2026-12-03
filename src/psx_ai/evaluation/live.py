"""Phase 8: live track record and data freshness.

Live track record
    Every daily run saves that day's predictions to data/processed/prediction_log/<date>.parquet
    (psx_ai.models.predict). Here they are compared with what happened afterwards, using the same
    labels as training (beat the universe median; psx_ai.features.labels). These predictions were
    made before the outcome existed, so this is the only test the model cannot have seen.

    Rules (configs/model.yaml live_check, fixed before the first live result):
    - a log file written more than ``late_days`` after its session is not counted as live;
    - a horizon needs ``min_sessions`` matured sessions before any conclusion ("too early");
    - no backfilling: sessions without a saved prediction are listed as missing.

Data freshness
    The latest date of each source the daily run depends on, with a warning when it is older
    than configs/model.yaml live_check.max_age_days.

Outputs:
    data/processed/live_track_record.json   (read by the API and dashboard)
    reports/live_track_record.md

Usage::

    psx-live-check
"""

from __future__ import annotations

import json
from datetime import date, datetime
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score

from psx_ai.config import PROJECT_ROOT, data_path, load_config
from psx_ai.features.build import FEATURES_FILE
from psx_ai.logging_utils import get_logger

log = get_logger(__name__)

OUTPUT = "live_track_record.json"


# ---------------------------------------------------------------- prediction log

def load_log(log_dir: Path) -> pd.DataFrame:
    """All saved predictions, with the session date and when the file was written."""
    frames = []
    for path in sorted(log_dir.glob("*.parquet")):
        df = pd.read_parquet(path)
        df["session"] = pd.Timestamp(path.stem)
        df["written"] = pd.Timestamp(datetime.fromtimestamp(path.stat().st_mtime))
        frames.append(df)
    return pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()


def late_sessions(saved: pd.DataFrame, late_days: int) -> list[pd.Timestamp]:
    """Sessions whose file was written more than late_days after the session (not live)."""
    if saved.empty:
        return []
    files = saved.groupby("session")["written"].first()
    return sorted(files[(files.dt.normalize() - files.index).dt.days > late_days].index)


def missing_sessions(saved: pd.DataFrame, trading_days: pd.Series) -> list[pd.Timestamp]:
    """Trading sessions between the first saved prediction and the latest data with no saved file."""
    if saved.empty:
        return []
    days = pd.Series(pd.to_datetime(trading_days).unique())
    days = days[(days >= saved["session"].min()) & (days <= days.max())]
    return sorted(set(days) - set(saved["session"]))


def _session_auc(y: pd.Series, p: pd.Series) -> float:
    return float(roc_auc_score(y, p)) if y.nunique() == 2 else np.nan


def score_horizon(rows: pd.DataFrame, h: int) -> pd.DataFrame:
    """One row per matured session: AUC, BUY / SELL hit rates and average forward returns.

    ``rows`` holds the saved predictions with the outcome columns fwd_ret_<h> and beat_<h>
    (1 if the stock beat the universe median, the training label)."""
    out = []
    for session, g in rows.groupby("session"):
        g = g.dropna(subset=[f"beat_{h}", f"prob_{h}"])
        if g.empty:
            continue
        buy, sell = g[g[f"signal_{h}"] == "BUY"], g[g[f"signal_{h}"] == "SELL"]
        out.append({
            "session": session, "stocks": len(g),
            "auc": _session_auc(g[f"beat_{h}"], g[f"prob_{h}"]),
            "buy_hit": buy[f"beat_{h}"].mean() if len(buy) else np.nan,
            "sell_hit": sell[f"beat_{h}"].mean() if len(sell) else np.nan,
            "buy_return": buy[f"fwd_ret_{h}"].mean() if len(buy) else np.nan,
            "sell_return": sell[f"fwd_ret_{h}"].mean() if len(sell) else np.nan,
            "all_return": g[f"fwd_ret_{h}"].mean(),
        })
    return pd.DataFrame(out)


def summarise(daily: pd.DataFrame, saved_sessions: int, h: int, min_sessions: int, backtest_auc: float | None) -> dict:
    n = len(daily)
    s = {"horizon": h, "saved_sessions": saved_sessions, "matured_sessions": n, "min_sessions": min_sessions,
         "status": "ok" if n >= min_sessions else "too_early", "backtest_auc": backtest_auc}
    if n:
        s.update({
            "auc": float(daily["auc"].mean()),
            "sessions_auc_above_half": int((daily["auc"] > 0.5).sum()),
            "buy_hit": float(daily["buy_hit"].mean()),
            "sell_hit": float(daily["sell_hit"].mean()),
            "buy_return": float(daily["buy_return"].mean()),
            "sell_return": float(daily["sell_return"].mean()),
            "all_return": float(daily["all_return"].mean()),
            "first_session": str(daily["session"].min().date()), "last_session": str(daily["session"].max().date()),
        })
    return s


def _backtest_auc(models_dir: Path, h: int) -> float | None:
    for name in (f"ensemble_h{h}", f"lgbm_h{h}"):
        path = models_dir / name / "evaluation.json"
        if path.exists():
            return float(json.loads(path.read_text(encoding="utf-8"))["overall"]["auc"])
    return None


def track_record(saved: pd.DataFrame, outcomes: pd.DataFrame, horizons: list[int], cfg: dict,
                 models_dir: Path) -> tuple[list[dict], dict[int, pd.DataFrame], list[pd.Timestamp]]:
    late = late_sessions(saved, cfg["late_days"])
    live = saved[~saved["session"].isin(late)]
    # The log's own label_<h> is the score label ("Buy"); the outcome label is called beat_<h> here.
    outcomes = outcomes.rename(columns={"date": "session", **{f"label_{h}": f"beat_{h}" for h in horizons}})
    merged = live.merge(outcomes, on=["session", "symbol"], how="left")
    summaries, daily = [], {}
    for h in horizons:
        if f"prob_{h}" not in merged:
            continue
        rows = merged[merged[f"prob_{h}"].notna()]
        daily[h] = score_horizon(rows, h)
        summaries.append(summarise(daily[h], rows["session"].nunique(), h, cfg["min_sessions"],
                                   _backtest_auc(models_dir, h)))
    return summaries, daily, late


# ---------------------------------------------------------------- data freshness

def _age(latest, today: date) -> int | None:
    if latest is None or pd.isna(latest):
        return None
    return (pd.Timestamp(today) - pd.Timestamp(latest).tz_localize(None).normalize()).days


def _latest_company_page(raw: Path) -> pd.Timestamp | None:
    """Median over companies of each company's newest saved page (most pages refresh together)."""
    root = raw / "psx" / "company_pages"
    newest = [max(p.stem for p in d.glob("*.html")) for d in root.glob("*") if d.is_dir() and any(d.glob("*.html"))]
    return pd.Series(pd.to_datetime(newest)).median() if newest else None


def freshness(processed: Path, models_dir: Path, today: date, limits: dict) -> list[dict]:
    from psx_ai.models.predict import dl_model_status

    def parquet_max(name: str, col: str):
        path = processed / name
        return pd.read_parquet(path, columns=[col])[col].max() if path.exists() else None

    sources = {
        "market_data": ("PSX daily prices", parquet_max("eod_equities.parquet", "date")),
        "indices": ("Index values", parquet_max("indices_official.parquet", "date")),
        "news": ("Business news", parquet_max("news.parquet", "published")),
        "predictions": ("AI predictions", parquet_max("predictions_latest.parquet", "date")),
        "company_pages": ("Company pages", _latest_company_page(data_path("raw"))),
    }
    meta = models_dir / "lgbm_h5" / "meta.json"
    trained = json.loads(meta.read_text(encoding="utf-8"))["trained_at"] if meta.exists() else None
    sources["lightgbm"] = ("AI model training", trained)

    out = []
    for key, (label, latest) in sources.items():
        age = _age(latest, today)
        limit = limits.get(key)
        ok = age is not None and (limit is None or age <= limit)
        out.append({"source": key, "label": label, "latest": None if latest is None else str(pd.Timestamp(latest).date()),
                    "age_days": age, "limit_days": limit, "ok": bool(ok)})

    live = load_config("model")["live"]
    data_end = sources["market_data"][1]
    if data_end is not None:
        # The DL model's own rule: its training data may be at most max_age_days older than the
        # latest session (psx_ai.models.predict.dl_model_status); otherwise live uses LightGBM only.
        use_dl, reason = dl_model_status(models_dir, live["dl_model"], pd.Timestamp(data_end), live["max_age_days"])
        metas = sorted(models_dir.glob(f"{live['dl_model']}_h*/meta.json"))
        train_end = json.loads(metas[0].read_text(encoding="utf-8"))["train_end"] if metas else None
        out.append({"source": "dl_model", "label": "Deep learning model data", "latest": None if train_end is None else
                    str(pd.Timestamp(train_end).date()), "age_days": None if train_end is None else
                    (pd.Timestamp(data_end) - pd.Timestamp(train_end)).days,
                    "limit_days": live["max_age_days"], "ok": use_dl, "note": reason})
    return out


# ---------------------------------------------------------------- report

def _pct(v) -> str:
    return "–" if v is None or pd.isna(v) else f"{v * 100:.1f}%"


def write_report(summaries: list[dict], daily: dict[int, pd.DataFrame], late, missing, fresh, cfg, path: Path) -> None:
    lines = ["# Live track record", "",
             f"Generated {datetime.now():%Y-%m-%d %H:%M}. Predictions saved on the day (data/processed/prediction_log) "
             "compared with what happened afterwards, using the training labels (beat the universe median). "
             f"Rules fixed before the first result: a file written more than {cfg['late_days']} days after its session "
             f"is not counted; no conclusion before {cfg['min_sessions']} matured sessions; no backfilling.", "",
             "## Summary by horizon", "",
             "| Horizon | Saved | Matured | Status | Live AUC | Backtest AUC | Sessions AUC > 0.5 | BUY hit | SELL hit | BUY return | SELL return |",
             "|---|---|---|---|---|---|---|---|---|---|---|"]
    for s in summaries:
        auc = f"{s['auc']:.3f}" if s.get("auc") is not None else "–"
        bt = f"{s['backtest_auc']:.3f}" if s["backtest_auc"] else "–"
        above = f"{s['sessions_auc_above_half']} of {s['matured_sessions']}" if s["matured_sessions"] else "–"
        lines.append(f"| {s['horizon']} | {s['saved_sessions']} | {s['matured_sessions']} | {s['status']} | {auc} | {bt} | "
                     f"{above} | {_pct(s.get('buy_hit'))} | {_pct(s.get('sell_hit'))} | {_pct(s.get('buy_return'))} | "
                     f"{_pct(s.get('sell_return'))} |")
    lines += ["", "BUY hit = share of BUY picks that beat the median (base 50%); SELL hit should be below 50%. "
              "Returns are average forward returns over the horizon, before costs.", ""]
    for h, d in daily.items():
        if d.empty:
            continue
        lines += [f"## Horizon {h}: by session", "",
                  d.assign(session=d["session"].dt.date).to_markdown(index=False, floatfmt=".3f"), ""]
    lines += ["## Gaps", "",
              f"Sessions with no saved prediction ({len(missing)}): " + (", ".join(str(x.date()) for x in missing) or "none"), "",
              f"Files written late, not counted ({len(late)}): " + (", ".join(str(x.date()) for x in late) or "none"), "",
              "## Data freshness", "",
              "| Source | Latest | Age (days) | Limit | OK |", "|---|---|---|---|---|"]
    for f in fresh:
        lines.append(f"| {f['label']} | {f['latest'] or f.get('note', '–')} | {f['age_days'] if f['age_days'] is not None else '–'} | "
                     f"{f['limit_days'] or '–'} | {'yes' if f['ok'] else '**no**'} |")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def run(processed: Path | None = None, models_dir: Path | None = None, today: date | None = None) -> dict:
    processed = processed or data_path("processed")
    models_dir = models_dir or PROJECT_ROOT / "models"
    today = today or date.today()
    model_cfg = load_config("model")
    cfg, horizons = model_cfg["live_check"], model_cfg["label"]["horizons"]

    saved = load_log(processed / "prediction_log")
    label_cols = [c for h in horizons for c in (f"fwd_ret_{h}", f"label_{h}")]
    outcomes = pd.read_parquet(processed / FEATURES_FILE, columns=["date", "symbol", *label_cols])
    if not saved.empty:
        outcomes = outcomes[outcomes["date"] >= saved["session"].min()]
        summaries, daily, late = track_record(saved, outcomes, horizons, cfg, models_dir)
    else:
        summaries, daily, late = [], {}, []
    trading_days = pd.read_parquet(processed / "eod_equities.parquet", columns=["date"])["date"]
    missing = missing_sessions(saved, trading_days)
    fresh = freshness(processed, models_dir, today, cfg["max_age_days"])

    for f in fresh:
        if not f["ok"]:
            log.warning("Stale data: %s latest %s (%s days, limit %s) %s", f["label"], f["latest"], f["age_days"],
                        f["limit_days"], f.get("note", ""))
    for s in summaries:
        log.info("Live h=%d: %d of %d saved sessions matured, AUC %s (%s)", s["horizon"], s["matured_sessions"],
                 s["saved_sessions"], f"{s['auc']:.3f}" if "auc" in s else "–", s["status"])
    if missing:
        log.warning("%d trading sessions have no saved prediction (the daily run did not run those days)", len(missing))

    result = {
        "generated": datetime.now().isoformat(timespec="seconds"),
        "rules": {"late_days": cfg["late_days"], "min_sessions": cfg["min_sessions"]},
        "horizons": summaries,
        "daily": {str(h): d.assign(session=d["session"].dt.strftime("%Y-%m-%d")).replace({np.nan: None}).to_dict("records")
                  for h, d in daily.items() if not d.empty},
        "missing_sessions": [str(x.date()) for x in missing],
        "late_sessions": [str(x.date()) for x in late],
        "freshness": fresh,
    }
    (processed / OUTPUT).write_text(json.dumps(result, indent=1), encoding="utf-8")
    write_report(summaries, daily, late, missing, fresh, cfg, PROJECT_ROOT / "reports" / "live_track_record.md")
    return result


def main() -> None:
    run()


if __name__ == "__main__":
    main()
