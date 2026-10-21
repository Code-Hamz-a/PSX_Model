"""Parsers for raw PSX files.

The PSX daily market summary (``mkt_summary/<date>.Z``) contains one pipe-separated
``closing11.lis`` file. Older files (~2014-2018) are gzip, newer ones are zip.

Row layout::

    15OCT2026|ABL|0807|Allied Bank Ltd|171.2|172|170.02|171.74|7716|170.98|||
    date     |sym|sec |company name   |open |high|low  |close |vol |ldcp
"""

from __future__ import annotations

import gzip
import io
import re
import zipfile
from pathlib import Path

import pandas as pd

COLUMNS = [
    "date", "symbol", "sector_code", "company_name",
    "open", "high", "low", "close", "volume", "ldcp",
]
PRICE_COLUMNS = ["open", "high", "low", "close", "ldcp"]

# Sector codes PSX uses for non-equity instruments.
STOCK_FUTURES_CODE = "40"
INDEX_FUTURES_CODE = "41"
# Debt: govt securities / TFCs ("36"), sukuk ("0036"), T-bills in pre-2015 files ("3610").
DEBT_CODES = {"36", "0036", "3610"}

# Company names carry corporate-action markers, e.g. "Oil & Gas DevXD". The marker stays
# for several sessions, so the actual ex-date is the first day a marker appears.
_EX_MARKER = re.compile(r"\s*\(?((?:X[DBR])+)\)?\s*$")


def decompress(payload: bytes) -> str:
    """Return the text inside a market summary file (zip or gzip)."""
    if payload[:2] == b"PK":
        with zipfile.ZipFile(io.BytesIO(payload)) as zf:
            data = zf.read(zf.namelist()[0])
    elif payload[:2] == b"\x1f\x8b":
        data = gzip.decompress(payload)
    else:
        raise ValueError("Unknown market summary format (not zip or gzip)")
    return data.decode("latin-1")


def is_valid_archive(payload: bytes) -> bool:
    return payload[:2] in (b"PK", b"\x1f\x8b")


def instrument_type(sector_code: str) -> str:
    if not sector_code:
        # Seen in one irregular file (2021-10-25): futures, TFCs and T-bills mixed together.
        return "unknown"
    if sector_code == STOCK_FUTURES_CODE:
        return "stock_future"
    if sector_code == INDEX_FUTURES_CODE:
        return "index_future"
    if sector_code in DEBT_CODES:
        return "debt"
    return "equity"


def parse_market_summary_text(text: str) -> pd.DataFrame:
    rows = [line.split("|")[: len(COLUMNS)] for line in text.splitlines() if line.strip()]
    df = pd.DataFrame(rows, columns=COLUMNS)

    df["date"] = pd.to_datetime(df["date"], format="%d%b%Y")
    for col in ["symbol", "sector_code", "company_name"]:
        df[col] = df[col].str.strip()
    for col in PRICE_COLUMNS:
        df[col] = pd.to_numeric(df[col], errors="coerce")
    df["volume"] = pd.to_numeric(df["volume"], errors="coerce").fillna(0).astype("int64")

    markers = df["company_name"].str.extract(_EX_MARKER, expand=False).fillna("")
    df["company_name"] = df["company_name"].str.replace(_EX_MARKER, "", regex=True).str.strip()
    df["ex_dividend"] = markers.str.contains("XD")
    df["ex_bonus"] = markers.str.contains("XB")
    df["ex_right"] = markers.str.contains("XR")
    df["instrument_type"] = df["sector_code"].map(instrument_type)
    return df


def parse_market_summary(source: bytes | str | Path) -> pd.DataFrame:
    """Parse a market summary file given its path or raw bytes."""
    payload = source if isinstance(source, bytes) else Path(source).read_bytes()
    return parse_market_summary_text(decompress(payload))
