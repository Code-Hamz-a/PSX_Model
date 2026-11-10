import pandas as pd

from psx_ai.fundamentals import announcements as an

T = pd.Timestamp


def test_event_types_from_titles():
    cases = [
        ("Financial Results for the Quarter Ended March 31, 2024", "Financial Results", "result"),
        ("Transmission of Quarterly Report for the Period Ended 2023-09-30", "Financial Results", "report_transmission"),
        ("Notice for Declaration of Cash Dividend for the Year Ended June 30, 2022", "Financial Results", "result"),
        ("Newspaper clippings - Credit of interim cash dividend", "Financial Results", "dividend"),
        ("BOARD MEETING", "Board Meetings", "board_results"),
        ("Board of Director Meeting", "Board Meetings", "board_results"),
        ("Board Meeting Other Than Financial Results", "Board Meetings", "board_other"),
        ("Board Meeting Rescheduled", "Board Meetings", "meeting_changed"),
        ("Notice of Annual General Meeting REVOKED", "Board Meetings", "meeting_changed"),
        ("Board Meeting In Progress", "Board Meetings", "meeting_in_progress"),
        ("Notice of Extraordinary General Meeting", "Board Meetings", "egm"),
        ("Notice of Annual General Meeting", "Board Meetings", "agm"),
        ("Disclosure of Interest by a Director CEO, or Executive of a listed company u/c 5.6.1", "Others", "insider"),
        ("DISCLOSURE UNDER TAKE OVER REGULATIONS", "Others", "insider"),
        ("Material Information", "Others", "material_info"),
        ("Unusual Movement in Share Price of Sitara Chemical Industries Limited", "Others", "unusual_movement"),
        ("Credit of Final Cash Dividend", "Others", "dividend"),
        ("Books Closure for Issuance of 300% Bonus Shares", "Others", "bonus_right"),
        ("Progress Report of Right Issue", "Others", "bonus_right"),
        ("Resignation of Director", "Others", "mgmt_change"),
        ("COMPANY SECRETARY", "Others", "mgmt_change"),
        ("BUY-BACK OF SHARES", "Others", "buyback"),
        ("Corporate Briefing Session", "Others", "briefing"),
        ("Change of Registered Office", "Others", "other"),
    ]
    for title, category, expected in cases:
        assert an.event_type(title, category) == expected, title


def test_result_kind():
    assert an.result_kind("Financial Results for the Year Ended June 30, 2023") == "annual"
    assert an.result_kind("Financial Results for the Half Year Ended December 31, 2023") == "interim"
    assert an.result_kind("Financial Results for the Quarter Ended 2024-03-31") == "interim"


def _raw(rows):
    return pd.DataFrame(rows, columns=["symbol", "copy", "category", "date", "title"])


def test_coverage_joins_overlapping_copies_and_keeps_gaps():
    raw = _raw([
        ["X", T("2020-03-01"), "Others", T("2020-01-10"), "a"],
        ["X", T("2020-03-01"), "Others", T("2020-02-20"), "b"],
        ["X", T("2020-06-01"), "Others", T("2020-02-20"), "b"],   # overlaps the first copy
        ["X", T("2020-06-01"), "Others", T("2020-05-01"), "c"],
        ["X", T("2021-01-01"), "Others", T("2020-11-01"), "d"],   # oldest item after the previous copy: gap
    ])
    cov = an.coverage(raw)
    assert cov[["start", "end"]].values.tolist() == [[T("2020-01-10"), T("2020-06-01")], [T("2020-11-01"), T("2021-01-01")]]


def test_unique_announcements_keeps_same_day_repeats_once_per_copy():
    raw = _raw([
        ["X", T("2020-03-01"), "Others", T("2020-02-01"), "Material Information"],
        ["X", T("2020-03-01"), "Others", T("2020-02-01"), "Material Information"],
        ["X", T("2020-06-01"), "Others", T("2020-02-01"), "Material Information"],
    ])
    out = an.unique_announcements(raw)
    assert len(out) == 2 and set(out["type"]) == {"material_info"}


def test_counts_use_only_announcements_up_to_the_signal_date():
    rows = pd.DataFrame({"symbol": "X", "date": pd.to_datetime(["2020-02-29", "2020-03-01", "2020-04-29", "2020-05-01"])})
    events = pd.DataFrame({"symbol": "X", "date": pd.to_datetime(["2020-03-01", "2020-03-01", "2020-01-15"])})
    counts = an._count_in_window(rows, events, 60)
    assert counts.tolist() == [1.0, 3.0, 2.0, 0.0]  # the window is (date - 60 days, date]


def test_segment_lookup_marks_rows_outside_coverage():
    rows = pd.DataFrame({"symbol": "X", "date": pd.to_datetime(["2020-01-05", "2020-03-01", "2020-08-01"])})
    cov = pd.DataFrame({"symbol": "X", "category": "Others", "start": [T("2020-01-10")], "end": [T("2020-06-01")]})
    seg = an._segment_at(rows, cov, "Others")
    assert seg["start"].isna().tolist() == [True, False, True]


def test_result_delay_against_the_company_habit():
    titles = ["Financial Results for the Quarter Ended September 30, 2019",
              "Financial Results for the Quarter Ended September 30, 2020",
              "Financial Results for the Quarter Ended September 30, 2021",
              "Financial Results for the Quarter Ended September 30, 3021"]  # typo: ignored
    ann = pd.DataFrame({"symbol": "X", "type": "result", "title": titles,
                        "date": pd.to_datetime(["2019-10-20", "2020-10-30", "2021-11-29", "2022-10-25"])})
    d = an.result_delays(ann).set_index("period_end")
    assert len(d) == 3
    assert d.loc[T("2021-09-30"), "habit"] == 25.0  # median of 20 and 30 days
    assert d.loc[T("2021-09-30"), "delay_vs_habit"] == 60.0 - 25.0
    assert pd.isna(d.loc[T("2020-09-30"), "delay_vs_habit"])  # needs two earlier results
