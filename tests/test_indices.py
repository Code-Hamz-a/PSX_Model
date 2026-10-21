from datetime import datetime
from pathlib import Path

import pandas as pd
import pytest

from psx_ai.data.indices import PKT, parse_constituents_page, parse_indices_page, reconstruct, snapshot_session

FIX = Path(__file__).parent / "fixtures"


def test_parse_indices_page():
    df = parse_indices_page((FIX / "psx_indices.html").read_text(encoding="utf-8")).set_index("index")
    k = df.loc["KSE100"]
    assert k["current"] == 165151.64 and k["change"] == -814.44 and k["change_pct"] == -0.49
    assert k["ldcp"] == pytest.approx(165151.64 + 814.44)
    assert {"KSE30", "KMI30", "ALLSHR"} <= set(df.index)


def test_parse_constituents_page():
    df = parse_constituents_page((FIX / "psx_constituents_KSE30.html").read_text(encoding="utf-8"), "KSE30")
    assert len(df) == 30
    assert df["weight_pct"].sum() == pytest.approx(100, abs=1)
    assert not df["symbol"].str.contains(" ").any()  # "AHCL XD" -> "AHCL"
    assert (df["free_float_m"] > 0).all()


@pytest.mark.parametrize("now, session", [
    ("2026-10-21 00:55", "2026-10-20"),   # before the open: yesterday's close
    ("2026-10-21 11:00", "2026-10-21"),   # during the session
    ("2026-10-24 12:00", "2026-10-23"),   # Saturday -> Friday
    ("2026-10-26 08:00", "2026-10-23"),   # Monday before the open -> Friday
])
def test_snapshot_session(now, session):
    assert str(snapshot_session(datetime.fromisoformat(now).replace(tzinfo=PKT))) == session


def _eod(rows):
    df = pd.DataFrame(rows, columns=["date", "symbol", "close", "ldcp", "ex_bonus", "ex_right", "adj_event"])
    df["date"] = pd.to_datetime(df["date"])
    df["valid_return"] = True
    return df


def test_reconstruct_is_cap_weighted_and_anchored():
    eod = _eod([
        ("2024-01-01", "A", 100, 100, False, False, ""), ("2024-01-02", "A", 110, 100, False, False, ""),
        ("2024-01-01", "B", 50, 50, False, False, ""), ("2024-01-02", "B", 50, 50, False, False, ""),
    ])
    # A: 1 share x 100 = 100 cap, B: 2 x 50 = 100 cap -> equal weights; returns +10% and 0%.
    idx = reconstruct(eod, pd.Series({"A": 1.0, "B": 2.0}), end_value=1050)
    assert idx.iloc[-1] == pytest.approx(1050)
    assert idx.iloc[-1] / idx.iloc[0] - 1 == pytest.approx(0.05)


def test_reconstruct_neutralises_bonus_but_not_dividend():
    eod = _eod([
        ("2024-01-01", "A", 100, 100, False, False, ""),
        ("2024-01-02", "A", 50, 50, True, False, "marked"),     # 1:1 bonus: price halves, index flat
        ("2024-01-03", "A", 45, 50, False, False, "marked"),    # Rs 5 dividend: price index falls
    ])
    idx = reconstruct(eod, pd.Series({"A": 1.0}), end_value=90)
    assert idx.tolist() == pytest.approx([100, 100, 90])
