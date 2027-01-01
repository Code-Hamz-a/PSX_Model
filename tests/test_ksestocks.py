from datetime import date

from psx_ai.data.ksestocks import classify, parse_page

ROW = '<tr><td>{}</td><td>{}</td><td>{}</td><td>{}</td><td>{}</td><td>{}</td><td>{}</td><td>{}</td></tr>'
PAGE = (
    "<table>"
    "<tr><td>Market Indexes</td><td></td></tr>"
    + ROW.format("KSE-100", "KSE-100 Index", "2,658.71", "2,711.92", "2,658.71", "2,710.54", "51.83", "467,942,944")
    + "<tr><td>AUTOMOBILE ASSEMBLER</td><td>(Number of traded companies in sector: 2)</td></tr>"
    + ROW.format("AGTL", "Al-Ghazi Tractors Limited", "63.50", "63.50", "63.00", "63.00", "0.30", "1,500")
    + ROW.format("INDU", "Indus Motor Company Limited", "48.75", "50.80", "48.65", "50.00", "1.75", "906,000")
    + "</table>"
)


def test_classify():
    day = date(2003, 1, 2)
    assert classify(PAGE, day) == "data"
    assert classify("<p>No data available for 2003-01-02</p>", day) == "no_data"
    # A "no data" message for another date, or an unknown page, is never taken as a holiday.
    assert classify("<p>No data available for 2003-01-03</p>", day) == "unknown"
    assert classify("<html>maintenance</html>", day) == "unknown"


def test_parse_page_keeps_stocks_not_indices():
    df = parse_page(PAGE, date(2003, 1, 2))
    assert df["symbol"].tolist() == ["AGTL", "INDU"]
    assert df.iloc[1].to_dict() == {
        "date": df.iloc[1]["date"], "symbol": "INDU", "company_name": "Indus Motor Company Limited",
        "sector": "AUTOMOBILE ASSEMBLER", "open": 48.75, "high": 50.8, "low": 48.65, "close": 50.0,
        "change": 1.75, "volume": 906000.0,
    }
    assert str(df.iloc[0]["date"].date()) == "2003-01-02"
