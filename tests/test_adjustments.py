import pandas as pd
import pytest

from psx_ai.data.adjustments import apply_adjustments, corporate_action_events


def _frame(rows):
    df = pd.DataFrame(rows, columns=["date", "symbol", "close", "ldcp", "ex_dividend"])
    df["date"] = pd.to_datetime(df["date"])
    df["open"] = df["high"] = df["low"] = df["close"]
    df["ex_bonus"] = df["ex_right"] = False
    df["company_name"] = df["symbol"]
    return df.sort_values(["symbol", "date"]).reset_index(drop=True)


def test_dividend_back_adjusts_earlier_prices():
    # Closed at 100, Rs 10 dividend -> next LDCP 90. Factor 0.9 applies to earlier rows.
    eq = apply_adjustments(_frame([
        ("2024-01-01", "AAA", 100.0, 99.0, False),
        ("2024-01-02", "AAA", 100.0, 100.0, False),
        ("2024-01-03", "AAA", 91.0, 90.0, True),
        ("2024-01-04", "AAA", 92.0, 91.0, True),
    ]))
    assert eq["adj_close"].tolist() == pytest.approx([90.0, 90.0, 91.0, 92.0])
    assert eq["adj_event"].tolist() == ["", "", "marked", ""]


def test_bonus_without_marker_is_applied():
    # 1:1 bonus / split: LDCP halves without an XD/XB marker.
    eq = apply_adjustments(_frame([
        ("2024-01-01", "BBB", 200.0, 200.0, False),
        ("2024-01-02", "BBB", 101.0, 100.0, False),
    ]))
    assert eq["adj_close"].tolist() == pytest.approx([100.0, 101.0])
    assert eq.loc[1, "adj_event"] == "unmarked"


def test_implausible_factor_is_not_applied():
    eq = apply_adjustments(_frame([
        ("2024-01-01", "CCC", 10.0, 10.0, False),
        ("2024-01-02", "CCC", 43.0, 43.0, False),  # LDCP 4.3x previous close: bad data
    ]))
    assert eq["adj_close"].tolist() == pytest.approx([10.0, 43.0])
    assert not eq.loc[1, "valid_return"]
    assert corporate_action_events(eq)["adj_event"].tolist() == ["suspicious"]


def test_whole_number_consolidation_is_applied():
    # 10 units -> 1 unit: LDCP is exactly 10x the previous close.
    eq = apply_adjustments(_frame([
        ("2024-01-01", "ETF", 11.06, 11.06, False),
        ("2024-01-02", "ETF", 111.0, 110.6, False),
    ]))
    assert eq["adj_close"].tolist() == pytest.approx([110.6, 111.0])
    assert eq.loc[1, "adj_event"] == "consolidation"
    assert eq["valid_return"].tolist() == [False, True]


def test_bad_print_is_blanked():
    from psx_ai.data.build_dataset import flag_bad_prints

    df = _frame([
        ("2016-09-08", "MUREB", 1201.10, 1187.57, False),
        ("2016-09-09", "MUREB", 77.43, 74.44, True),
        ("2016-09-15", "MUREB", 1200.18, 1191.10, False),
    ])
    assert flag_bad_prints(df).tolist() == [False, True, False]


def test_gap_after_missing_session_is_not_a_corporate_action():
    # 2024-01-02 file is missing: on 01-03 every symbol's LDCP differs from 01-01 close.
    rows = []
    for i in range(30):
        sym = f"S{i}"
        rows += [
            ("2024-01-01", sym, 100.0, 100.0, False),
            ("2024-01-03", sym, 106.0, 105.0, False),
        ]
    eq = apply_adjustments(_frame(rows))
    assert (eq.loc[eq["date"] == "2024-01-03", "adj_event"] == "missing_session").all()
    assert (eq["adj_factor"] == 1.0).all()
