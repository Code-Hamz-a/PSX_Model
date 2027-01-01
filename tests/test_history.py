import math

import pandas as pd

from psx_ai.data.history import ks_to_raw, sector_codes_by_name

SECTORS = {"0804": "Cement", "0822": "Paper, Board & Packaging", "0813": "Inv. Banks / Inv. Cos. / Securities Cos."}
RULES = {"min_rows_per_day": 3, "floor_period": ["2008-08-27", "2008-12-15"],
         "sector_aliases": {"PAPER & BOARD": "0822"},
         "price_limit": {"down_pct": 5.0, "min_rupees": 1.0, "tolerance_pct": 0.25, "tolerance_rupees": 0.05},
         "price_limit_unclear": ["2008-06-01", "2009-06-30"]}


def row(day, symbol, close, change, low=None, high=None, sector="CEMENT", name="Co Ltd", open_=None):
    low = close if low is None else low
    high = close if high is None else high
    return {"date": pd.Timestamp(day), "symbol": symbol, "company_name": name, "sector": sector,
            "open": close if open_ is None else open_, "high": high, "low": low, "close": close,
            "change": change, "volume": 100}


def frame(rows):
    return pd.DataFrame(rows)


def test_sector_names_match_ignoring_case_and_punctuation():
    codes = sector_codes_by_name(SECTORS, RULES["sector_aliases"])
    assert codes["cement"] == "0804"
    assert codes["inv banks inv cos securities cos"] == "0813"
    assert codes["paper board"] == "0822"


def test_ldcp_is_close_minus_change_and_sector_mapped():
    ks = frame([row("2005-03-01", s, 10.0, 0.5) for s in ["A", "B", "C"]]
               + [row("2005-03-01", "D", 20.0, -1.0, sector="PAPER & BOARD"),
                  row("2005-03-01", "E", 5.0, 0.0, sector="Unknown Sector")])
    raw, stats = ks_to_raw(ks, SECTORS, RULES)
    got = raw.set_index("symbol")
    assert got.loc["A", "ldcp"] == 9.5
    assert got.loc["D", "ldcp"] == 21.0
    assert got.loc["A", "sector_code"] == "0804"
    assert got.loc["D", "sector_code"] == "0822"
    assert pd.isna(got.loc["E", "sector_code"])
    assert stats["rows_without_sector"] == 1
    assert not got[["ex_dividend", "ex_bonus", "ex_right"]].any().any()
    assert (got["instrument_type"] == "equity").all()


def test_stale_close_blanked_but_row_kept():
    ks = frame([row("2012-05-15", "GFIL", 3.05, 0.0, low=3.35, high=4.05, open_=4.05),
                row("2012-05-15", "MOVE", 3.05, 0.2, low=3.35, high=4.05),
                row("2012-05-15", "OK", 10.0, 0.0)])
    raw, stats = ks_to_raw(ks, SECTORS, RULES)
    got = raw.set_index("symbol")
    assert all(math.isnan(got.loc["GFIL", c]) for c in ["open", "high", "low", "close", "ldcp"])
    assert got.loc["GFIL", "volume"] == 100
    assert got.loc["MOVE", "close"] == 3.05  # change is not 0: kept, only counted
    assert stats["stale_close_rows"] == 1
    assert stats["close_outside_range_with_change_kept"] == 1


def test_incomplete_pages_dropped_except_during_the_2008_floor():
    ks = frame([row("2003-02-05", "A", 10.0, 0.0),                           # 1 row: incomplete
                *[row("2003-02-06", s, 10.0, 0.0) for s in ["A", "B", "C"]],
                row("2008-10-30", "A", 10.0, 0.0)])                          # 1 row, floor period
    raw, stats = ks_to_raw(ks, SECTORS, RULES)
    assert stats["incomplete_days_dropped"] == ["2003-02-05"]
    assert sorted(raw["date"].dt.date.astype(str).unique()) == ["2003-02-06", "2008-10-30"]


def test_drop_beyond_price_limit_is_adjusted_as_corporate_action():
    # FFC fell 14% (beyond 5%): ex-date. Other moves +1%, +1%, -5%, -11.1%: median -2%,
    # so LDCP = close / 0.98.
    ks = frame([row("2004-08-23", "FFC", 112.40, -18.85),
                row("2004-08-23", "B", 101.0, 1.0),
                row("2004-08-23", "C", 50.5, 0.5),
                row("2004-08-23", "D", 95.0, -5.0),     # exactly at the limit: trading
                row("2004-08-23", "E", 8.0, -1.0)])     # Re 1 on a cheap stock: trading
    raw, stats = ks_to_raw(ks, SECTORS, RULES)
    got = raw.set_index("symbol")
    assert math.isclose(got.loc["FFC", "ldcp"], 112.40 / 0.98)
    assert got.loc["D", "ldcp"] == 100.0 and got.loc["E", "ldcp"] == 9.0
    assert stats["limit_breaches_adjusted"] == 1 and stats["limit_breaches_suspicious"] == 0
    assert not got["forced_suspicious"].any()


def test_drop_beyond_limit_in_unclear_period_is_suspicious():
    ks = frame([row("2009-01-20", "A", 80.0, -20.0), row("2009-01-20", "B", 10.0, 0.0),
                row("2009-01-20", "C", 10.0, 0.0)])
    raw, stats = ks_to_raw(ks, SECTORS, RULES)
    got = raw.set_index("symbol")
    assert got.loc["A", "forced_suspicious"] and got.loc["A", "ldcp"] == 100.0
    assert stats["limit_breaches_suspicious"] == 1


def test_forced_suspicious_becomes_a_suspicious_event():
    from psx_ai.data.adjustments import detect_corporate_actions
    eq = pd.DataFrame({
        "symbol": ["A", "A"], "date": pd.to_datetime(["2009-01-19", "2009-01-20"]),
        "close": [100.0, 80.0], "ldcp": [100.0, 100.0],
        "ex_dividend": False, "ex_bonus": False, "ex_right": False, "forced_suspicious": [False, True]})
    out = detect_corporate_actions(eq)
    assert out["adj_event"].tolist() == ["", "suspicious"]
    assert out["adj_ratio"].isna().all()


def _panel(start, end, seed):
    import numpy as np

    from psx_ai.features.technical import FEATURE_COLUMNS

    rng = np.random.default_rng(seed)
    dates = pd.bdate_range(start, end)
    df = pd.DataFrame([(d, f"S{i}") for d in dates for i in range(10)], columns=["date", "symbol"])
    for col in FEATURE_COLUMNS:
        df[col] = rng.normal(size=len(df))
    df["in_universe"] = True
    df["label_5"] = (df[FEATURE_COLUMNS[0]] > 0).astype(float)
    df["fwd_ret_5"] = df[FEATURE_COLUMNS[0]] / 100
    return df


def test_walk_forward_trains_on_history_but_scores_the_live_rows():
    from psx_ai.evaluation.walk_forward import run_walk_forward

    params = {"n_estimators": 5, "min_child_samples": 5, "verbose": -1}
    live = _panel("2016-01-01", "2019-12-31", 0)
    hist = pd.concat([_panel("2010-01-01", "2015-12-31", 1), live], ignore_index=True)
    plain_preds, plain_folds = run_walk_forward(live, 5, 2018, 25, params)
    preds, folds = run_walk_forward(live, 5, 2018, 25, params, train_df=hist)

    assert list(folds["test_year"]) == list(plain_folds["test_year"]) == [2018, 2019]
    assert list(folds["train_end"]) == list(plain_folds["train_end"])
    # Same test rows as without history; more training rows (the 2010-2015 part).
    pd.testing.assert_frame_equal(preds[["date", "symbol"]], plain_preds[["date", "symbol"]])
    extra = int((hist["date"] < pd.Timestamp("2016-01-01")).sum())
    assert list(folds["train_rows"] - plain_folds["train_rows"]) == [extra, extra]
