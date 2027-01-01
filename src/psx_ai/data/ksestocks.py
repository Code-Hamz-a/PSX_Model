"""Daily market summaries for 2003-2013 from ksestocks.com, before PSX's own files start (2014).

ksestocks.com republishes the PSX daily market summary: per stock Open, High, Low, Close,
Change and Volume, grouped by sector, plus the main indices. Checked on 2027-01-01: for
2015-06-01 the close and volume of all 332 symbols it shares with our PSX files were equal.
Its robots.txt allows all paths and the site has no terms page; the data itself is PSX's, so
a public or commercial product still needs a PSX data licence.

Each day is one form request (POST sdate=YYYY-MM-DD). Pages are saved gzip-compressed and
never modified:

    data/raw/ksestocks/market_summary/<YYYY>/<YYYY-MM-DD>.html.gz

The download is resumable: saved days are skipped, and days the site has no data for
("No data available for <date>", e.g. holidays) are recorded in ``_no_data_dates.txt``.
``psx-ksestocks parse`` turns the saved pages into one table:

    data/interim/ksestocks_market_summary.parquet

Usage::

    psx-ksestocks download                          # configs start_date .. end_date
    psx-ksestocks download --start 2003-01-01 --end 2003-01-31
    psx-ksestocks parse
"""

from __future__ import annotations

import argparse
import gzip
import hashlib
import re
import time
from datetime import date
from html.parser import HTMLParser
from pathlib import Path

import pandas as pd
import requests

from psx_ai.config import data_path, load_config
from psx_ai.data.download import trading_day_candidates
from psx_ai.logging_utils import get_logger

log = get_logger(__name__)

NO_DATA = re.compile(r"No data available for (\d{4}-\d{2}-\d{2})")
SECTOR_COUNT = re.compile(r"\(Number of traded companies in sector: *\d+\)")
COLUMNS = ["date", "symbol", "company_name", "sector", "open", "high", "low", "close", "change", "volume"]


def raw_dir() -> Path:
    path = data_path("raw") / "ksestocks" / "market_summary"
    path.mkdir(parents=True, exist_ok=True)
    return path


def raw_file_path(day: date) -> Path:
    return raw_dir() / f"{day:%Y}" / f"{day:%Y-%m-%d}.html.gz"


def _no_data_log() -> Path:
    return raw_dir() / "_no_data_dates.txt"


def load_no_data_dates() -> set[str]:
    path = _no_data_log()
    return set(path.read_text(encoding="utf-8").split()) if path.exists() else set()


def classify(html: str, day: date) -> str:
    """'data', 'no_data' (the site says so for this very date) or 'unknown'."""
    m = NO_DATA.search(html)
    if m:
        return "no_data" if m.group(1) == f"{day:%Y-%m-%d}" else "unknown"
    return "data" if SECTOR_COUNT.search(html) else "unknown"


def fetch(session: requests.Session, url: str, day: date, timeout: float, max_retries: int) -> str:
    for attempt in range(1, max_retries + 1):
        try:
            resp = session.post(url, data={"sdate": f"{day:%Y-%m-%d}"}, timeout=timeout)
            resp.raise_for_status()
            return resp.text
        except requests.RequestException as exc:
            wait = 2 ** attempt * 5
            log.warning("Attempt %d/%d failed for %s: %s (retry in %ds)", attempt, max_retries, day, exc, wait)
            time.sleep(wait)
    raise RuntimeError(f"Giving up on {day} after {max_retries} attempts")


def download(start: date, end: date) -> dict[str, int]:
    cfg = load_config("data")["ksestocks"]
    session = requests.Session()
    session.headers["User-Agent"] = cfg["user_agent"]
    no_data = load_no_data_dates()
    stats = {"saved": 0, "skipped": 0, "no_data": 0, "unknown": 0, "same_as_previous": 0}
    previous_hash = None

    for day in trading_day_candidates(start, end):
        key = f"{day:%Y-%m-%d}"
        target = raw_file_path(day)
        if target.exists() or key in no_data:
            stats["skipped"] += 1
            continue
        html = fetch(session, cfg["url"], day, cfg["timeout_seconds"], cfg["max_retries"])
        kind = classify(html, day)
        if kind == "no_data":
            with open(_no_data_log(), "a", encoding="utf-8") as f:
                f.write(f"{key}\n")
            stats["no_data"] += 1
            log.info("%s: no data (holiday)", key)
        elif kind == "data":
            body = html.split('name="sdate"', 1)[-1]  # the page's own date field differs by day
            digest = hashlib.sha256(body.encode("utf-8", "replace")).hexdigest()
            if digest == previous_hash:
                stats["same_as_previous"] += 1
                log.warning("%s: page identical to the previous day; saved, check before use", key)
            previous_hash = digest
            target.parent.mkdir(parents=True, exist_ok=True)
            tmp = target.with_suffix(".part")
            tmp.write_bytes(gzip.compress(html.encode("utf-8")))
            tmp.replace(target)  # never leave half-written files
            stats["saved"] += 1
            log.info("%s: saved (%d KB)", key, len(html) // 1024)
        else:
            stats["unknown"] += 1  # not recorded: asked again next run
            log.warning("%s: page not recognised (%d bytes); not saved", key, len(html))
        time.sleep(cfg["request_delay_seconds"])

    log.info("Done: %s", stats)
    return stats


class _Rows(HTMLParser):
    """Collect the text of every table cell, row by row."""

    def __init__(self):
        super().__init__()
        self.rows: list[list[str]] = []
        self._row: list[str] | None = None
        self._cell: list[str] = []
        self._in_cell = False

    def handle_starttag(self, tag, attrs):
        if tag == "tr":
            self._row = []
        elif tag in ("td", "th") and self._row is not None:
            self._in_cell, self._cell = True, []

    def handle_endtag(self, tag):
        if tag in ("td", "th") and self._row is not None and self._in_cell:
            self._row.append(" ".join("".join(self._cell).split()))
            self._in_cell = False
        elif tag == "tr" and self._row is not None:
            if any(self._row):
                self.rows.append(self._row)
            self._row = None

    def handle_data(self, data):
        if self._in_cell:
            self._cell.append(data)


def _number(text: str) -> float | None:
    text = text.replace(",", "").strip()
    try:
        return float(text)
    except ValueError:
        return None


def parse_page(html: str, day: date) -> pd.DataFrame:
    """One row per stock (indices and their futures left out), with its sector."""
    p = _Rows()
    p.feed(html)
    rows, sector = [], None
    for r in p.rows:
        if len(r) == 2 and SECTOR_COUNT.fullmatch(r[1] or ""):
            sector = r[0]
        elif len(r) == 2 and r[0] == "Market Indexes":
            sector = None
        elif len(r) == 8 and sector is not None:
            values = [_number(v) for v in r[2:]]
            if values[3] is None:  # no close: not a stock row
                continue
            rows.append([pd.Timestamp(day), r[0], r[1], sector, *values])
    return pd.DataFrame(rows, columns=COLUMNS)


def parse_all() -> pd.DataFrame:
    frames = []
    for path in sorted(raw_dir().glob("*/*.html.gz")):
        day = date.fromisoformat(path.name[:10])
        frames.append(parse_page(gzip.decompress(path.read_bytes()).decode("utf-8", "replace"), day))
    out = pd.concat(frames, ignore_index=True) if frames else pd.DataFrame(columns=COLUMNS)
    out["volume"] = out["volume"].round().astype("Int64")
    target = data_path("interim") / "ksestocks_market_summary.parquet"
    target.parent.mkdir(parents=True, exist_ok=True)
    out.to_parquet(target, index=False)
    log.info("Parsed %d days, %d rows, %d symbols -> %s", len(frames), len(out), out["symbol"].nunique(), target)
    return out


def main(argv: list[str] | None = None) -> None:
    cfg = load_config("data")["ksestocks"]
    parser = argparse.ArgumentParser(description="ksestocks.com market summaries for 2003-2013")
    sub = parser.add_subparsers(dest="command", required=True)
    dl = sub.add_parser("download", help="download daily pages (resumable)")
    dl.add_argument("--start", type=date.fromisoformat, default=date.fromisoformat(cfg["start_date"]))
    dl.add_argument("--end", type=date.fromisoformat, default=date.fromisoformat(cfg["end_date"]))
    sub.add_parser("parse", help="saved pages -> data/interim/ksestocks_market_summary.parquet")
    args = parser.parse_args(argv)
    if args.command == "download":
        download(args.start, args.end)
    else:
        parse_all()


if __name__ == "__main__":
    main()
