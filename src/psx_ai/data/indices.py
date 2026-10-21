"""PSX indices: official daily snapshots and reconstructed history.

Official values (https://dps.psx.com.pk/indices) give today's high/low/current/change for every
index but no history; PSX's historical index downloads are not accessible. So:

1. `psx-update-indices` stores the official snapshot every day (a real history builds up
   over time) and the constituents (symbol, free-float shares, weight) of KSE100, KSE30, KMI30.
2. History before the first stored snapshot is *reconstructed*: a free-float market-cap
   weighted price index of today's constituents over our daily prices, scaled so its last
   value equals the official value. It is an approximation (constituents and free floats
   change over time, index capping is ignored) and is labelled as such.

Outputs:
    data/raw/psx/indices/<date>.html, constituents_<CODE>_<date>.html
    data/processed/indices_official.parquet      one row per (date, index)
    data/processed/index_constituents.parquet    latest constituents per index
    data/processed/indices_history.parquet       date, index, value, official (bool)
"""

from __future__ import annotations

import argparse
import html
import re
from datetime import date, datetime, time, timedelta, timezone
from pathlib import Path

import numpy as np
import pandas as pd
import requests

from psx_ai.config import data_path, load_config
from psx_ai.logging_utils import get_logger

log = get_logger(__name__)

INDICES_URL = "https://dps.psx.com.pk/indices"
CONSTITUENTS_URL = "https://dps.psx.com.pk/indices/{code}"
# Shown on the dashboard. ALLSHR has no constituents page: all listed companies, weighted by
# free-float shares from the company knowledge base.
MAIN_INDICES = {"KSE100": "KSE-100 Index", "KSE30": "KSE-30 Index", "KMI30": "KMI-30 Index", "ALLSHR": "All Share Index"}
CONSTITUENT_INDICES = ["KSE100", "KSE30", "KMI30"]


def _cells(row_html: str, tag: str = "td") -> list[str]:
    return [re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", c))).strip()
            for c in re.findall(rf"<{tag}[^>]*>(.*?)</{tag}>", row_html, flags=re.S)]


def _num(v: str) -> float | None:
    v = v.replace(",", "").replace("%", "").strip()
    try:
        return float(v)
    except ValueError:
        return None


def parse_indices_page(page: str) -> pd.DataFrame:
    rows = []
    for r in re.findall(r"<tr[^>]*>(.*?)</tr>", page, flags=re.S):
        c = _cells(r)
        if len(c) == 6 and _num(c[3]) is not None:
            code = c[0].split(" (")[0].strip()
            rows.append({"index": code, "high": _num(c[1]), "low": _num(c[2]), "current": _num(c[3]),
                         "change": _num(c[4]), "change_pct": _num(c[5])})
    df = pd.DataFrame(rows).drop_duplicates("index")
    df["ldcp"] = df["current"] - df["change"]
    return df


def parse_constituents_page(page: str, code: str) -> pd.DataFrame:
    head = _cells(page, "th")
    rows = [_cells(r) for r in re.findall(r"<tr[^>]*>(.*?)</tr>", page, flags=re.S)]
    rows = [r for r in rows if len(r) == len(head)]
    df = pd.DataFrame(rows, columns=head)
    return pd.DataFrame({
        "index": code,
        # Symbols carry ex-markers on ex-dates, e.g. "AHCL XD".
        "symbol": df["SYMBOL"].str.split().str[0],
        "name": df["NAME"],
        "weight_pct": df["IDX WTG (%)"].map(_num),
        "free_float_m": df["FREEFLOAT (M)"].map(_num),
        "market_cap_m": df["MARKET CAP (M)"].map(_num),
    })


def _get(session: requests.Session, url: str) -> str:
    resp = session.get(url, timeout=30)
    resp.raise_for_status()
    return resp.text


PKT = timezone(timedelta(hours=5))


def snapshot_session(now: datetime | None = None) -> date:
    """Trading session the values on the indices page belong to.

    Before the open (or on a weekend) the page still shows the previous session's close.
    Exchange holidays are not known, so the previous weekday is assumed.
    """
    now = (now or datetime.now(PKT)).astimezone(PKT)
    day = now.date()
    if now.weekday() < 5 and now.time() >= time(9, 15):
        return day
    day -= timedelta(days=1)
    while day.weekday() >= 5:
        day -= timedelta(days=1)
    return day


def update_official(as_of: date | None = None) -> pd.DataFrame:
    """Download the official snapshot and constituents; append to the processed files."""
    cfg = load_config("data")["psx"]
    session = requests.Session()
    session.headers["User-Agent"] = cfg["user_agent"]
    as_of = as_of or snapshot_session()
    raw = data_path("raw") / "psx" / "indices"
    raw.mkdir(parents=True, exist_ok=True)
    processed = data_path("processed")

    page = _get(session, INDICES_URL)
    (raw / f"{as_of:%Y-%m-%d}.html").write_text(page, encoding="utf-8")
    snap = parse_indices_page(page).assign(date=pd.Timestamp(as_of))
    official_file = processed / "indices_official.parquet"
    if official_file.exists():
        old = pd.read_parquet(official_file)
        snap = pd.concat([old[old["date"] != pd.Timestamp(as_of)], snap], ignore_index=True)
    snap.sort_values(["date", "index"]).to_parquet(official_file, index=False)

    frames = []
    for code in CONSTITUENT_INDICES:
        p = _get(session, CONSTITUENTS_URL.format(code=code))
        (raw / f"constituents_{code}_{as_of:%Y-%m-%d}.html").write_text(p, encoding="utf-8")
        frames.append(parse_constituents_page(p, code))
    pd.concat(frames, ignore_index=True).to_parquet(processed / "index_constituents.parquet", index=False)
    log.info("Official snapshot for %d indices, constituents for %s", snap["index"].nunique(), CONSTITUENT_INDICES)
    return snap


def price_return_factors(eod: pd.DataFrame) -> pd.Series:
    """Daily *price* return per (symbol, date) for a price index such as KSE-100.

    Cash dividends lower the index (it is not a total-return index), but bonus shares, rights
    and splits are neutralised by PSX's divisor adjustment. So use close/prev_close, except on
    days with a bonus/right/split where close/LDCP (PSX's adjusted reference) is used.
    """
    eod = eod.sort_values(["symbol", "date"])
    prev = eod.groupby("symbol")["close"].shift()
    raw_ret = eod["close"] / prev
    share_event = eod["ex_bonus"] | eod["ex_right"] | eod["adj_event"].isin(["unmarked", "consolidation"])
    ret = raw_ret.where(~share_event, eod["close"] / eod["ldcp"])
    ret = ret.where(eod["valid_return"] & ret.between(0.5, 1.5))  # drop data glitches
    return pd.Series(ret.to_numpy(), index=pd.MultiIndex.from_frame(eod[["date", "symbol"]]))


def reconstruct(eod: pd.DataFrame, weights: pd.Series, end_value: float) -> pd.Series:
    """Cap-weighted price index of `weights` (free-float shares by symbol), scaled to end_value.

    Each day's return is the free-float-cap weighted average of member returns, using the
    previous day's capitalisation (free-float shares x previous close).
    """
    members = eod[eod["symbol"].isin(weights.index)]
    factors = price_return_factors(members).unstack("symbol")
    close = members.pivot(index="date", columns="symbol", values="close").reindex(factors.index).ffill()
    cap_prev = close.shift() * weights.reindex(close.columns).to_numpy()
    ret = factors - 1
    valid = ret.notna() & cap_prev.notna()
    daily = (ret.where(valid, 0) * cap_prev.where(valid, 0)).sum(axis=1) / cap_prev.where(valid).sum(axis=1)
    level = (1 + daily.fillna(0)).cumprod()
    return level / level.iloc[-1] * end_value


def build_history() -> pd.DataFrame:
    """Reconstructed history up to the first official snapshot, official values after it."""
    processed = data_path("processed")
    official = pd.read_parquet(processed / "indices_official.parquet")
    constituents = pd.read_parquet(processed / "index_constituents.parquet")
    eod = pd.read_parquet(processed / "eod_equities.parquet",
                          columns=["date", "symbol", "close", "ldcp", "ex_bonus", "ex_right", "adj_event", "valid_return"])
    last_eod = eod["date"].max()

    out = []
    for code in MAIN_INDICES:
        off = official[official["index"] == code].sort_values("date")
        if off.empty:
            continue
        # Anchor on the official close of the last session we have prices for: the snapshot
        # taken on that date, else the previous-close (LDCP) of the next day's snapshot.
        same_day = off[off["date"] == last_eod]
        next_day = off[off["date"] > last_eod]
        if len(same_day):
            anchor = same_day["current"].iloc[-1]
        elif len(next_day):
            anchor = next_day["ldcp"].iloc[0]
        else:
            anchor = off["current"].iloc[-1]

        if code == "ALLSHR":
            weights = _all_share_weights()
        else:
            c = constituents[constituents["index"] == code]
            weights = pd.Series(c["free_float_m"].to_numpy(), index=c["symbol"])
        recon = reconstruct(eod, weights, anchor)
        first_official = off["date"].min()
        hist = pd.DataFrame({"date": recon.index, "value": recon.to_numpy(), "official": False})
        hist = hist[hist["date"] < first_official]
        # A snapshot may be taken during the session; the next snapshot's LDCP is that day's
        # true close, so prefer it where available.
        values = off["current"].to_numpy().copy()
        values[:-1] = np.where(off["ldcp"].to_numpy()[1:] > 0, off["ldcp"].to_numpy()[1:], values[:-1])
        off_rows = pd.DataFrame({"date": off["date"].to_numpy(), "value": values, "official": True})
        out.append(pd.concat([hist, off_rows], ignore_index=True).assign(index=code))

    history = pd.concat(out, ignore_index=True).sort_values(["index", "date"])
    history.to_parquet(processed / "indices_history.parquet", index=False)
    log.info("Index history: %s", history.groupby("index")["date"].agg(["min", "max", "count"]).to_dict("index"))
    return history


def _all_share_weights() -> pd.Series:
    import json

    kdir = data_path("processed") / "knowledge" / "companies"
    w = {}
    for f in kdir.glob("*.json"):
        ff = json.loads(f.read_text(encoding="utf-8")).get("equity", {}).get("free_float_shares")
        if ff:
            w[f.stem] = ff / 1e6
    return pd.Series(w)


def main() -> None:
    parser = argparse.ArgumentParser(description="Update official PSX index values and rebuild history")
    parser.add_argument("--history-only", action="store_true", help="skip downloading")
    args = parser.parse_args()
    if not args.history_only:
        update_official()
    build_history()


if __name__ == "__main__":
    main()
