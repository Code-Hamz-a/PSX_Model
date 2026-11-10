import pandas as pd

from psx_ai.data import external


def test_discover_links_keeps_documents_once_and_in_order():
    page = """
    <a href="https://sbp.org/a/tb.xlsx">x</a> <a href='https://sbp.org/a/Old.XLS?v=2'>y</a>
    <a href="https://sbp.org/a/tb.xlsx">again</a> <a href="https://sbp.org/a/note.pdf">p</a>
    <a href="/relative/skip.xlsx">r</a>
    """
    assert external.discover_links(page, ["xls", "xlsx"]) == ["https://sbp.org/a/tb.xlsx", "https://sbp.org/a/Old.XLS"]


def test_file_name_is_safe():
    assert external._file_name("https://x.org/a/Repatriation%28Archive%29.xls?v=1") == "Repatriation(Archive).xls"
    assert external._file_name("https://x.org/My%20File.xlsx") == "My_File.xlsx"


def test_quarterly_snapshots_takes_the_last_of_each_quarter():
    stamps = ["20190817101010", "20190901000000", "20191115000000", "20200105000000", "20191220000000"]
    assert external.quarterly_snapshots(stamps) == ["20190901000000", "20191220000000", "20200105000000"]


def test_bulletin_issues_picks_chosen_months_and_the_newest():
    base = "https://sbp.org/statistical-bulletin/412"
    page = f"""
    <a href="{base}/statistical-bulletin-june-2012">old</a> <a href="{base}/statistical-bulletin-june-2020">a</a>
    <a href="{base}/statistical-bulletin-april-2020">skip</a> <a href="{base}/statistical-bulletin-december-2020">b</a>
    <a href="{base}/copy-statistical-bulletin-september-2026">newest</a> <a href="{base}">list</a>
    """
    assert external.bulletin_issues(page, ["june", "december"], 2013) == [
        f"{base}/statistical-bulletin-june-2020", f"{base}/statistical-bulletin-december-2020",
        f"{base}/copy-statistical-bulletin-september-2026"]


def test_world_bank_rows_skip_blanks():
    payload = [{"page": 1}, [{"date": "2024", "value": 2.5}, {"date": "2023", "value": None}]]
    assert external.world_bank_rows(payload, "X", "Name") == [{"indicator": "X", "name": "Name", "year": 2024, "value": 2.5}]
    assert external.world_bank_rows([{"message": "none"}], "X", "Name") == []


def test_gdelt_rows():
    payload = {"timeline": [{"series": "Tone", "data": [{"date": "20240105T000000Z", "value": -1.5}]}]}
    assert external.gdelt_rows(payload, "imf", "tone") == [{"date": "2024-01-05", "topic": "imf", "measure": "tone", "value": -1.5}]
    assert external.gdelt_rows({}, "imf", "tone") == []


def test_statement_rows_are_long_and_skip_blanks():
    table = pd.DataFrame({pd.Timestamp("2025-06-30"): [10.0, None], pd.Timestamp("2024-06-30"): [8.0, 3.0]}, index=["Sales", "EPS"])
    rows = external.statement_rows("OGDC", "income", "annual", table)
    assert {"symbol": "OGDC", "statement": "income", "freq": "annual", "period": "2025-06-30", "item": "Sales", "value": 10.0} in rows
    assert len(rows) == 3
    assert external.statement_rows("OGDC", "income", "annual", None) == []
