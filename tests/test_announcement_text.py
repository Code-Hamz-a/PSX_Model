"""Test C2: timing rules of the announcement text model (no look-ahead)."""

import numpy as np
import pandas as pd

from psx_ai.fundamentals import announcement_text as at

CFG = {"first_scored_year": 2019, "text_model": {"ngram": [1, 2], "min_df": 1, "C": 1.0, "max_iter": 200}}


def test_clean_title_masks_digits_and_own_name():
    drop = {"lucky", "cement", "luck"}
    assert at.clean_title("Lucky Cement: Results for Quarter Ended 31-03-2025", drop) == "results for quarter ended # # #"


def test_name_words_from_symbol_and_names():
    eod = pd.DataFrame({"symbol": ["OGDC", "OGDC"], "company_name": ["Oil & Gas Dev.Co", "Oil and Gas Development"]})
    words = at.name_words(eod)["OGDC"]
    assert {"ogdc", "oil", "gas", "dev", "co", "development"} <= words


def _panel():
    dates = pd.bdate_range("2024-01-01", periods=12)
    p = pd.DataFrame({"symbol": "AAA", "date": dates, "in_universe": True, "label_5": np.arange(12) % 2})
    return p.astype({"label_5": float})


def test_reaction_label_is_label_of_row_before_last_session_before_date():
    p = _panel()
    d = p["date"].iloc[4]                                   # announcement on session 4
    ann = pd.DataFrame({"symbol": ["AAA"], "date": [d]})
    out = at.reaction_labels(ann, p, 5).iloc[0]
    assert out["s_date"] == p["date"].iloc[3]                # last session strictly before d
    assert out["label"] == p["label_5"].iloc[2]              # label_5 of the row before s: close(s) -> close(s+5)
    assert out["window_end"] == p["date"].iloc[8]            # s + 5


def test_reaction_label_needs_universe_on_the_label_row():
    p = _panel()
    p.loc[2, "in_universe"] = False
    ann = pd.DataFrame({"symbol": ["AAA"], "date": [p["date"].iloc[4]]})
    assert np.isnan(at.reaction_labels(ann, p, 5).iloc[0]["label"])


def test_year_is_scored_only_by_windows_ended_before_it():
    rng = np.random.default_rng(0)
    rows = []
    for year in (2017, 2018, 2019):
        for i in range(40):
            good = i % 2
            rows.append({"date": pd.Timestamp(year, 3, 1) + pd.Timedelta(days=i), "type": "x",
                         "title_clean": "good news" if good else "bad news", "label": float(good),
                         "window_end": pd.Timestamp(year, 3, 10) + pd.Timedelta(days=i)})
    # A 2018 announcement whose window ends in 2019 must not train the 2019 model: give it a
    # label that contradicts the rest so any leak would show in its own score.
    rows.append({"date": pd.Timestamp(2018, 12, 28), "type": "x", "title_clean": "odd", "label": 1.0,
                 "window_end": pd.Timestamp(2019, 1, 4)})
    rows.append({"date": pd.Timestamp(2019, 6, 1), "type": "x", "title_clean": "odd", "label": 1.0,
                 "window_end": pd.Timestamp(2019, 6, 8)})
    ann = pd.DataFrame(rows)
    sessions = pd.Series(pd.bdate_range("2017-01-02", "2019-12-31"))
    scored, years = at.yearly_scores(ann, sessions, CFG)
    assert scored.loc[scored["date"].dt.year == 2018, "score"].isna().all()    # before first_scored_year
    odd_2019 = scored[(scored["title_clean"] == "odd") & (scored["date"].dt.year == 2019)]["score"].iloc[0]
    assert abs(odd_2019) < 1e-9 or odd_2019 < 0.05        # never seen "odd" in training: no learned lift
    assert list(years["year"]) == [2019]
    good = scored[(scored["title_clean"] == "good news") & (scored["date"].dt.year == 2019)]["score"]
    assert (good > 0).all()


def test_daily_features_use_only_announcements_before_the_date():
    panel = pd.DataFrame({"symbol": "AAA", "date": pd.to_datetime(["2024-03-10", "2024-03-11", "2024-05-01", "2018-06-01"])})
    scored = pd.DataFrame({"symbol": "AAA", "date": pd.to_datetime(["2024-03-01", "2024-03-10", "2024-03-10"]),
                           "score": [0.2, -0.1, -0.3]})
    f = at.daily_features(panel, scored, 2019)
    first = f.iloc[0]                                           # 10 Mar: only the 1 Mar item
    assert first["ann_text_last_30"] == 0.2 and first["ann_text_min_30"] == 0.2
    assert np.isnan(first["ann_text_mean_7"]) and first["has_ann_text_30"] == 1.0
    second = f.iloc[1]                                          # 11 Mar: all three
    assert np.isclose(second["ann_text_mean_30"], 0.2 / 3 - 0.4 / 3)
    assert second["ann_text_min_30"] == -0.3 and np.isclose(second["ann_text_mean_7"], -0.2)
    third = f.iloc[2]                                           # 1 May: nothing in 30 days, all in 90
    assert third["has_ann_text_30"] == 0.0 and np.isnan(third["ann_text_last_30"])
    assert np.isclose(third["ann_text_mean_90"], -0.2 / 3)
    assert f.iloc[3].drop(["symbol", "date"]).isna().all()      # before the first scored year


def test_symbol_without_announcements_gets_flag_zero():
    panel = pd.DataFrame({"symbol": ["BBB"], "date": pd.to_datetime(["2024-03-10"])})
    scored = pd.DataFrame({"symbol": ["AAA"], "date": pd.to_datetime(["2024-03-01"]), "score": [0.1]})
    f = at.daily_features(panel, scored, 2019)
    assert f.iloc[0]["has_ann_text_30"] == 0.0 and np.isnan(f.iloc[0]["ann_text_mean_90"])
