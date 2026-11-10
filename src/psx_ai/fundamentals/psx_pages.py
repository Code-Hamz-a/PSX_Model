"""As-reported company results from archived PSX company pages, with the date each became public.

Each archived copy of dps.psx.com.pk/company/<SYMBOL> shows four years of annual results, four
quarters, the share count and the latest announcements. From all copies of a company:

* every reported value is kept in the version first seen (as reported, not later restated);
* its ``known_date`` is the day after the company's own result announcement for that period, when
  one is found; otherwise the day after the first copy that shows it; and only for results already
  on the company's first copy, period end + a measured publication lag (configs/fundamentals.yaml).

Output: data/processed/fundamentals_psx.parquet (long: one row per symbol, period and item) and
data/processed/shares_psx.parquet (share count per copy).
"""

from __future__ import annotations

import gzip
import re
from pathlib import Path

import pandas as pd
from dateutil import parser as dparser

from psx_ai.config import data_path, load_config
from psx_ai.knowledge.psx_company import parse_company_page
from psx_ai.logging_utils import get_logger

log = get_logger(__name__)

VALUES_FILE = "fundamentals_psx.parquet"
SHARES_FILE = "shares_psx.parquet"

MONTHS = {m: i for i, m in enumerate(
    ["january", "february", "march", "april", "may", "june", "july", "august", "september", "october", "november", "december"], 1)}
QUARTER = re.compile(r"^Q([1-4])\s+(\d{4})$")
ISO_END = re.compile(r"(?:ended|ending|as at|as on)\s*(?:on\s*)?(\d{4}-\d\d-\d\d)", re.I)
TEXT_END = re.compile(r"(?:ended|ending|as at|as on)\s*(?:on\s*)?(.{6,30}?\d{4})", re.I)
ORDINAL = re.compile(r"(\d)(st|nd|rd|th)\b", re.I)


def fiscal_month(text: str | None) -> int | None:
    """'June' -> 6. PSX shows the fiscal year end as a month name."""
    return MONTHS.get(str(text).strip().lower()) if text else None


def period_info(label: str, fy_month: int | None) -> tuple[str, int, int, pd.Timestamp | None] | None:
    """(freq, fiscal year, quarter, period end) for a PSX period label such as '2019' or 'Q1 2020'.

    PSX labels a fiscal year by the calendar year it ends in (OGDC '2019' = July 2018 - June 2019),
    and 'Q1 2020' is the first quarter of that fiscal year (OGDC: July - September 2019). Annual
    figures are given quarter 4. The period end needs the fiscal year-end month.
    """
    label = str(label).strip()
    m = QUARTER.match(label)
    if m:
        freq, q, fy = "quarterly", int(m.group(1)), int(m.group(2))
    elif re.fullmatch(r"\d{4}", label):
        freq, q, fy = "annual", 4, int(label)
    else:
        return None
    end = None
    if fy_month:
        fy_end = pd.Timestamp(year=fy, month=fy_month, day=1) + pd.offsets.MonthEnd(0)
        end = (fy_end - pd.DateOffset(months=3 * (4 - q))) + pd.offsets.MonthEnd(0)
    return freq, fy, q, end


def result_period(title: str) -> pd.Timestamp | None:
    """Period end named in a result announcement title, e.g. '... Quarter Ended 2024-03-31'."""
    m = ISO_END.search(title)
    if m:
        ts = pd.to_datetime(m.group(1), errors="coerce")  # some titles carry impossible dates (2023-09-31)
        return None if pd.isna(ts) else ts
    m = TEXT_END.search(title)
    if not m:
        return None
    text = ORDINAL.sub(r"\1", m.group(1)).replace(",", ", ")
    try:
        ts = pd.Timestamp(dparser.parse(text, fuzzy=True, ignoretz=True, default=pd.Timestamp("2000-01-01").to_pydatetime()))
    except (ValueError, OverflowError):
        return None
    return (ts + pd.offsets.MonthEnd(0)).normalize()  # periods end on a month end


def read_copies(root: Path) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Values, result announcements and share counts from every archived copy."""
    values, announcements, shares = [], [], []
    for folder in sorted(p for p in root.iterdir() if p.is_dir()):
        symbol = folder.name
        for f in sorted(folder.glob("*.html.gz")):
            copy = pd.Timestamp(f.name[:8])
            try:
                page = parse_company_page(gzip.open(f, "rt", encoding="utf-8", errors="ignore").read())
            except Exception as exc:  # a damaged copy should not stop the build
                log.warning("Skipping %s: %s", f, exc)
                continue
            fy_month = fiscal_month((page.get("profile") or {}).get("fiscal_year_end"))
            if (page.get("equity") or {}).get("shares"):
                shares.append({"symbol": symbol, "copy": copy, "shares": float(page["equity"]["shares"])})
            for freq in ("annual", "quarterly"):
                for label, items in ((page.get("financials") or {}).get(freq) or {}).items():
                    info = period_info(label, fy_month)
                    if info is None:
                        continue
                    for item, value in (items or {}).items():
                        if value is not None:
                            values.append({"symbol": symbol, "copy": copy, "freq": info[0], "fy": info[1], "q": info[2],
                                           "period_end": info[3], "item": item, "value": float(value)})
            for a in page.get("announcements") or []:
                if a.get("category") == "Financial Results":
                    announcements.append({"symbol": symbol, "date": a.get("date"), "title": a.get("title") or ""})
    return pd.DataFrame(values), pd.DataFrame(announcements), pd.DataFrame(shares)


def announcement_dates(announcements: pd.DataFrame) -> pd.DataFrame:
    """Earliest result announcement per symbol and period end."""
    if announcements.empty:
        return pd.DataFrame(columns=["symbol", "period_end", "announced"])
    a = announcements.drop_duplicates()
    a = a.assign(announced=pd.to_datetime(a["date"], format="mixed", errors="coerce"),
                 period_end=a["title"].map(result_period))
    a = a.dropna(subset=["announced", "period_end"])
    a["period_end"] = pd.to_datetime(a["period_end"])
    return a.groupby(["symbol", "period_end"], as_index=False)["announced"].min()


def assign_known_dates(values: pd.DataFrame, announced: pd.DataFrame, lag_days: dict[str, int]) -> pd.DataFrame:
    """First-seen version of each value, and the date it became public (see module docstring)."""
    v = values.sort_values("copy").drop_duplicates(["symbol", "freq", "fy", "q", "item"], keep="first")
    v = v.rename(columns={"copy": "first_seen"})
    first_copy = values.groupby("symbol")["copy"].min().rename("first_copy")
    v = v.join(first_copy, on="symbol").merge(announced, on=["symbol", "period_end"], how="left")

    next_day = pd.Timedelta(days=1)
    seen = v["first_seen"] + next_day
    lag = pd.to_timedelta(v["freq"].map(lag_days), unit="D")
    assumed = (v["period_end"] + lag).where(v["first_seen"].eq(v["first_copy"]) & v["period_end"].notna())

    use_ann = v["announced"].notna() & (v["announced"] <= v["first_seen"])
    use_lag = ~use_ann & assumed.notna() & (assumed < seen)
    v["known_date"] = seen
    v.loc[use_lag, "known_date"] = assumed[use_lag]
    v.loc[use_ann, "known_date"] = v.loc[use_ann, "announced"] + next_day
    v["date_source"] = "archive_copy"
    v.loc[use_lag, "date_source"] = "assumed_lag"
    v.loc[use_ann, "date_source"] = "announcement"
    return v.drop(columns=["first_copy"]).reset_index(drop=True)


def build() -> pd.DataFrame:
    cfg = load_config("fundamentals")["psx_pages"]
    root = data_path("raw") / "psx" / "company_snapshots"
    values, announcements, shares = read_copies(root)
    log.info("Read %d values, %d result announcements, %d share counts", len(values), len(announcements), len(shares))
    log.info("Items: %s", values["item"].value_counts().head(12).to_dict())
    out = assign_known_dates(values, announcement_dates(announcements), cfg["lag_days"])
    log.info("Known dates by source: %s", out["date_source"].value_counts().to_dict())

    processed = data_path("processed")
    out.to_parquet(processed / VALUES_FILE, index=False)
    shares.to_parquet(processed / SHARES_FILE, index=False)
    log.info("Wrote %s (%d rows, %d symbols)", processed / VALUES_FILE, len(out), out["symbol"].nunique())
    return out
