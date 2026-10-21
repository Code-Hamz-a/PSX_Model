import gzip
import io
import zipfile

import pytest

from psx_ai.data.parsers import decompress, parse_market_summary, parse_market_summary_text

SAMPLE = (
    "15OCT2026|ABL|0807|Allied Bank Ltd|171.2|172|170.02|171.74|7716|170.98|||\n"
    "15OCT2026|OGDC|0820|Oil & Gas DevXD|300.51|304.9|300.21|302.25|1200090|299.74|||\n"
    "15OCT2026|NBF|8980|NAMCO Bal Fund XB|6.29|6.51|5.15|5.79|203000|5.99|||\n"
    "15OCT2026|AGP-CDEC|40|AGP Limited|0.0|0|0|166.68|0|164.68|||\n"
    "15OCT2026|KSE30-DEC|41|KSE30|0|0|0|0|0|0|||\n"
    "15OCT2026|P01GHS020927|36|1 Year GHS|0|0|0|0|0|0|||\n"
)


def _zip(text: str) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        zf.writestr("closing11.lis", text)
    return buf.getvalue()


@pytest.mark.parametrize("payload", [_zip(SAMPLE), gzip.compress(SAMPLE.encode())])
def test_decompress_zip_and_gzip(payload):
    assert decompress(payload) == SAMPLE


def test_decompress_rejects_html():
    with pytest.raises(ValueError):
        decompress(b"<html>not found</html>")


def test_parse_fields_and_types():
    df = parse_market_summary_text(SAMPLE)
    abl = df[df["symbol"] == "ABL"].iloc[0]
    assert str(abl["date"].date()) == "2026-10-15"
    assert abl["close"] == 171.74
    assert abl["volume"] == 7716
    assert abl["ldcp"] == 170.98


def test_corporate_action_markers_are_extracted():
    df = parse_market_summary_text(SAMPLE).set_index("symbol")
    assert df.loc["OGDC", "company_name"] == "Oil & Gas Dev"
    assert df.loc["OGDC", "ex_dividend"]
    assert df.loc["NBF", "company_name"] == "NAMCO Bal Fund"
    assert df.loc["NBF", "ex_bonus"]
    assert not df.loc["ABL", "ex_dividend"]


def test_instrument_types():
    df = parse_market_summary_text(SAMPLE).set_index("symbol")
    assert df.loc["ABL", "instrument_type"] == "equity"
    assert df.loc["AGP-CDEC", "instrument_type"] == "stock_future"
    assert df.loc["KSE30-DEC", "instrument_type"] == "index_future"
    assert df.loc["P01GHS020927", "instrument_type"] == "debt"


def test_parse_from_bytes():
    assert len(parse_market_summary(_zip(SAMPLE))) == 6
