import os
from datetime import date

import pandas as pd

from psx_ai.evaluation import live

CFG = {"late_days": 3, "min_sessions": 2}


def _save(log_dir, session, probs, written=None):
    """A saved prediction file for three stocks, optionally with a chosen write time."""
    df = pd.DataFrame({
        "date": pd.Timestamp(session), "symbol": ["AAA", "BBB", "CCC"], "prob_5": probs,
        "signal_5": ["BUY", "HOLD", "SELL"], "label_5": ["Strong Buy", "Hold", "Sell"],  # score labels, not outcomes
    })
    path = log_dir / f"{session}.parquet"
    df.to_parquet(path)
    if written:
        t = pd.Timestamp(written).timestamp()
        os.utime(path, (t, t))


def _outcomes(sessions, beat):
    rows = []
    for s in sessions:
        for sym, b, r in zip(["AAA", "BBB", "CCC"], beat, [0.03, 0.0, -0.02]):
            rows.append({"date": pd.Timestamp(s), "symbol": sym, "fwd_ret_5": r, "label_5": b})
    return pd.DataFrame(rows)


def test_track_record_uses_outcome_labels_not_score_labels(tmp_path):
    _save(tmp_path, "2026-11-02", [0.7, 0.5, 0.3], "2026-11-02 18:00")
    _save(tmp_path, "2026-11-03", [0.6, 0.5, 0.4], "2026-11-03 18:00")
    saved = live.load_log(tmp_path)
    out = _outcomes(["2026-11-02", "2026-11-03"], [1.0, 1.0, 0.0])
    summaries, daily, late = live.track_record(saved, out, [5], CFG, tmp_path)
    s = summaries[0]
    assert late == [] and s["matured_sessions"] == 2 and s["status"] == "ok"
    assert s["auc"] == 1.0 and s["buy_hit"] == 1.0 and s["sell_hit"] == 0.0
    assert abs(s["buy_return"] - 0.03) < 1e-12 and abs(s["sell_return"] + 0.02) < 1e-12


def test_late_files_are_not_counted_and_unmatured_sessions_wait(tmp_path):
    _save(tmp_path, "2026-11-02", [0.7, 0.5, 0.3], "2026-11-09 10:00")  # written 7 days later
    _save(tmp_path, "2026-11-03", [0.6, 0.5, 0.4], "2026-11-03 18:00")
    saved = live.load_log(tmp_path)
    out = _outcomes(["2026-11-02", "2026-11-03"], [1.0, 1.0, 0.0])
    out.loc[out["date"] == "2026-11-03", ["fwd_ret_5", "label_5"]] = None  # outcome not known yet
    summaries, daily, late = live.track_record(saved, out, [5], CFG, tmp_path)
    assert late == [pd.Timestamp("2026-11-02")]
    assert summaries[0]["saved_sessions"] == 1 and summaries[0]["matured_sessions"] == 0
    assert summaries[0]["status"] == "too_early" and daily[5].empty


def test_missing_sessions_are_listed_not_filled(tmp_path):
    _save(tmp_path, "2026-11-02", [0.7, 0.5, 0.3])
    _save(tmp_path, "2026-11-05", [0.7, 0.5, 0.3])
    saved = live.load_log(tmp_path)
    days = pd.Series(pd.to_datetime(["2026-10-30", "2026-11-02", "2026-11-03", "2026-11-04", "2026-11-05", "2026-11-06"]))
    assert live.missing_sessions(saved, days) == [pd.Timestamp("2026-11-03"), pd.Timestamp("2026-11-04"),
                                                  pd.Timestamp("2026-11-06")]


def test_age_in_days_handles_timezones():
    assert live._age(pd.Timestamp("2026-11-10 16:56", tz="UTC"), date(2026, 11, 11)) == 1
    assert live._age("2026-11-01", date(2026, 11, 11)) == 10
    assert live._age(None, date(2026, 11, 11)) is None
