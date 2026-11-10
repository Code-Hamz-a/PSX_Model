"""Announcement NLP: event types from PSX announcement titles, and daily point-in-time features.

Source: the announcements tab of archived PSX company pages (data/raw/psx/company_snapshots) and
the current pages (data/raw/psx/company_pages). Each page lists the latest ten announcements of
each category (Financial Results, Board Meetings, Others) with the date PSX published them.

Event types come from ordered regular-expression rules on the title (first match wins), so every
label can be traced to a rule. Titles are short and often generic ("Material Information"), so the
type says what kind of event happened, not whether it was good or bad news.

Coverage: a copy dated C whose oldest item in a category is dated m shows every item of that
category published in (m, C]. Overlapping copies are joined into covered segments. A count over a
window is only filled when the whole window lies inside one segment; otherwise it is missing,
so a gap between copies never looks like "no announcements".

An announcement dated t is used from the signal of day t (signals are computed after the close
and trades happen at the next session), so nothing is used before it was public.

Output: data/processed/announcements.parquet, announcement_coverage.parquet and
announcement_features.parquet.
"""

from __future__ import annotations

import gzip
import re
from pathlib import Path

import numpy as np
import pandas as pd

from psx_ai.config import data_path, load_config
from psx_ai.features.build import FEATURES_FILE
from psx_ai.fundamentals.features import _ns
from psx_ai.fundamentals.psx_pages import result_period
from psx_ai.knowledge.psx_company import parse_company_page
from psx_ai.logging_utils import get_logger

log = get_logger(__name__)

ANNOUNCEMENTS_FILE = "announcements.parquet"
COVERAGE_FILE = "announcement_coverage.parquet"
OUTPUT_FILE = "announcement_features.parquet"

_MEETING = r"(MEETING|\bAGM\b|\bEOGM\b|\bEGM\b|\bBOD\b)"
_CHANGED = r"(RESCHEDUL|REVOK|POSTPON|CANCEL|ADJOURN)"

# Ordered rules for titles outside the Financial Results tab; the first match wins.
RULES: list[tuple[str, str]] = [
    ("meeting_changed", rf"^(?=.*{_MEETING})(?=.*{_CHANGED})"),
    ("board_other", r"OTHER THAN (THE )?FINANCIAL|OTHER THAN RESULT"),
    ("meeting_in_progress", r"\bIN PROGRESS\b|CONCLUSION OF (THE )?(BOARD|MEETING)|MEETING CONCLUDED"),
    ("agm", r"ANNUAL GENERAL MEETING|\bAGM\b"),
    ("egm", r"EXTRA[- ]?ORDINARY GENERAL MEETING|\bEOGM\b|\bEGM\b"),
    ("board_results", r"BOARD MEETING|\bBOD MEETING|MEETING OF (THE )?BOARD|BOARD OF DIRECTORS?'? MEETING|CLOSED PERIOD"),
    ("report_transmission", r"\bTRANSMISSION\b|\bTRANSMITTAL\b"),
    ("result", r"FINANCIAL RESULT|\b(QUARTERLY|ANNUAL|HALF[- ]YEARLY) RESULT"),
    ("insider", r"DISCLOSURE OF INTEREST|5\.6\.1|SUBSTANTIAL SHAREHOLDER|\bINSIDER\b|\b(PURCHASE|SALE|ACQUISITION|DISPOSAL|TRANSACTION)S? (OF|IN) (THE )?SHARES BY"
               r"|SHARES ACQUIRED BY|TAKE ?OVER|INTENTION TO ACQUIRE|5\.6\.[0-9]"),
    ("buyback", r"BUY[- ]?BACK|PURCHASE OF (ITS )?OWN SHARES"),
    ("unusual_movement", r"UNUSUAL (MOVEMENT|PRICE|VOLUME|ACTIVITY|TRADING)|PRICE (AND|&|OR) VOLUME MOVEMENT|MOVEMENT IN (THE )?(SHARE )?PRICE"),
    ("material_info", r"MATERIAL INFORMATION|PRICE[- ]SENSITIVE|MATERIAL EVENT|INSIDE INFORMATION|ENQUIRY ON NEWS"),
    ("dividend", r"DIVIDEND"),
    ("bonus_right", r"\bBONUS\b|\bRIGHTS? SHARE|\bRIGHTS? ISSUE|\bRIGHTS? OFFER"),
    ("mgmt_change", r"\bAPPOINT|\bRESIGN|ELECTION OF DIRECTOR|\bELECTED\b|\bCESSATION|\bRETIRE|\bNOMINAT|\bCO-?OPT|CASUAL VACANCY|\bDEMISE\b|PASSED AWAY"
                    r"|CHANGE OF MEMBER|BOARD CHANGES|^(COMPANY SECRETARY|DIRECTORS?|CHIEF FINANCIAL OFFICER|CHIEF EXECUTIVE OFFICER)$"
                    r"|CHANGE (OF|IN) (THE )?(DIRECTOR|CHIEF|CEO|CFO|COO|CHAIRMAN|CHAIRPERSON|COMPANY SECRETARY|MANAGEMENT|MANAGING|BOARD|HEAD|AUDITOR)"),
    ("briefing", r"BRIEFING|BRIEF SESSION|\bANALYST|INVESTOR (MEET|PRESENTATION|CALL)"),
    ("production_sales", r"PRODUCTION AND SALES|SALES DATA|SALES FIGURES|PRODUCTION DATA|MONTHLY SALES"),
]
_COMPILED = [(name, re.compile(pattern)) for name, pattern in RULES]
_TRANSMISSION = re.compile(r"\bTRANSMISSION\b|\bTRANSMITTAL\b|\bREPORT\b")
_RESULT = re.compile(r"RESULT|ACCOUNTS|FINANCIAL STATEMENT|(QUARTER|YEAR|PERIOD) ENDED")
_ANNUAL = re.compile(r"\bYEAR ENDED\b|\bANNUAL\b")
_HALF_OR_QUARTER = re.compile(r"HALF|QUARTER|NINE|MONTHS|PERIOD")


def event_type(title: str, category: str) -> str:
    """Event type of one announcement (see RULES)."""
    t = " ".join((title or "").upper().split())
    if category == "Financial Results":
        if _TRANSMISSION.search(t):
            return "report_transmission"
        if _RESULT.search(t):
            return "result"
    for name, pattern in _COMPILED:
        if pattern.search(t):
            return name
    return "other"


def result_kind(title: str) -> str:
    """'annual' for full-year results, otherwise 'interim'."""
    t = (title or "").upper()
    return "annual" if _ANNUAL.search(t) and not _HALF_OR_QUARTER.search(t) else "interim"


def read_pages(raw_psx: Path) -> pd.DataFrame:
    """Every announcement row of every archived and current company page."""
    rows = []

    def add(symbol: str, copy: pd.Timestamp, text: str, name: str) -> None:
        try:
            page = parse_company_page(text)
        except Exception as exc:  # a damaged copy should not stop the build
            log.warning("Skipping %s: %s", name, exc)
            return
        for a in page.get("announcements") or []:
            rows.append({"symbol": symbol, "copy": copy, "category": a.get("category"), "date": a.get("date"),
                         "title": a.get("title") or ""})

    for folder in sorted(p for p in (raw_psx / "company_snapshots").iterdir() if p.is_dir()):
        for f in sorted(folder.glob("*.html.gz")):
            add(folder.name, pd.Timestamp(f.name[:8]), gzip.open(f, "rt", encoding="utf-8", errors="ignore").read(), str(f))
    current = raw_psx / "company_pages"
    if current.exists():
        for folder in sorted(p for p in current.iterdir() if p.is_dir()):
            for f in sorted(folder.glob("*.html")):
                add(folder.name, pd.Timestamp(f.stem), f.read_text(encoding="utf-8", errors="ignore"), str(f))
    out = pd.DataFrame(rows, columns=["symbol", "copy", "category", "date", "title"])
    out["date"] = pd.to_datetime(out["date"], format="mixed", errors="coerce")
    return out.dropna(subset=["date", "category"])


def unique_announcements(raw: pd.DataFrame) -> pd.DataFrame:
    """One row per announcement. Identical titles on the same day keep the largest count seen on one copy."""
    key = ["symbol", "category", "date", "title"]
    n = raw.groupby([*key, "copy"]).size().groupby(level=key).max()
    out = n.index.repeat(n.to_numpy()).to_frame(index=False)
    out["type"] = [event_type(t, c) for t, c in zip(out["title"], out["category"])]
    return out.sort_values(["symbol", "date"]).reset_index(drop=True)


def coverage(raw: pd.DataFrame) -> pd.DataFrame:
    """Covered segments (start, end] per symbol and category, from overlapping copies."""
    pages = raw.groupby(["symbol", "category", "copy"])["date"].min().rename("start").reset_index()
    pages = pages.assign(end=pages["copy"]).sort_values(["symbol", "category", "start"])
    segments = []
    for (symbol, category), g in pages.groupby(["symbol", "category"], sort=False):
        start = end = None
        for s, e in zip(g["start"], g["end"]):
            if start is None or s > end:  # (s, e] does not touch the current segment
                if start is not None:
                    segments.append((symbol, category, start, end))
                start, end = s, e
            else:
                end = max(end, e)
        segments.append((symbol, category, start, end))
    return pd.DataFrame(segments, columns=["symbol", "category", "start", "end"])


def _segment_at(rows: pd.DataFrame, cov: pd.DataFrame, category: str) -> pd.DataFrame:
    """Start and end of the covered segment of ``category`` that contains each row's date (NaT if none)."""
    seg = _ns(_ns(cov[cov["category"] == category], "start"), "end").sort_values("start")
    left = _ns(rows[["symbol", "date"]].reset_index(), "date").sort_values("date")
    m = pd.merge_asof(left, seg[["symbol", "start", "end"]], left_on="date", right_on="start", by="symbol", direction="backward")
    m = m.set_index("index").reindex(rows.index)
    inside = (m["date"] > m["start"]) & (m["date"] <= m["end"])
    return m[["start", "end"]].where(inside)


def _count_in_window(rows: pd.DataFrame, events: pd.DataFrame, days: int) -> pd.Series:
    """Events dated in (date - days, date] for each row."""
    ev = _ns(events.groupby(["symbol", "date"]).size().rename("n").reset_index(), "date").sort_values(["symbol", "date"])
    ev["cum"] = ev.groupby("symbol")["n"].cumsum()
    ev = ev.sort_values("date")

    def cum_at(dates: pd.Series) -> pd.Series:
        left = pd.DataFrame({"symbol": rows["symbol"], "date": dates}).reset_index()
        left = _ns(left, "date").sort_values("date")
        m = pd.merge_asof(left, ev[["symbol", "date", "cum"]], on="date", by="symbol", direction="backward")
        return m.set_index("index")["cum"].reindex(rows.index).fillna(0.0)

    return cum_at(rows["date"]) - cum_at(rows["date"] - pd.Timedelta(days=days))


def result_delays(ann: pd.DataFrame) -> pd.DataFrame:
    """Days from period end to the first result announcement, and the company's usual delay before it."""
    r = ann[ann["type"] == "result"].copy()
    # Typos such as "3018" are dropped: only period ends within a year before the announcement are kept.
    ends = r["title"].map(result_period)
    plausible = [e is not None and d - pd.Timedelta(days=400) < e < d for e, d in zip(ends, r["date"])]
    r["period_end"] = pd.to_datetime(ends.where(plausible), errors="coerce").astype("datetime64[ns]")
    r["kind"] = r["title"].map(result_kind)
    r = r.dropna(subset=["period_end"]).sort_values("date").drop_duplicates(["symbol", "period_end"], keep="first")
    r["delay"] = (r["date"] - r["period_end"]).dt.days
    r = r[(r["delay"] > 0) & (r["delay"] < 400)].sort_values(["symbol", "kind", "date"])
    g = r.groupby(["symbol", "kind"])["delay"]
    r["habit"] = g.transform(lambda s: s.expanding().median().shift())
    r["n_before"] = g.cumcount()
    r["delay_vs_habit"] = (r["delay"] - r["habit"]).where(r["n_before"] >= 2)
    return r[["symbol", "date", "kind", "period_end", "delay", "habit", "delay_vs_habit"]]


def build() -> pd.DataFrame:
    raw = read_pages(data_path("raw") / "psx")
    log.info("Read %d announcement rows from %d page copies", len(raw), raw.groupby(["symbol", "copy"]).ngroups)
    ann = unique_announcements(raw)
    cov = coverage(raw)
    processed = data_path("processed")
    ann.to_parquet(processed / ANNOUNCEMENTS_FILE, index=False)
    cov.to_parquet(processed / COVERAGE_FILE, index=False)
    log.info("Unique announcements: %d for %d symbols; types: %s", len(ann), ann["symbol"].nunique(),
             ann["type"].value_counts().to_dict())
    return ann


def build_features() -> pd.DataFrame:
    cfg = load_config("fundamentals")["announcements"]
    processed = data_path("processed")
    ann = pd.read_parquet(processed / ANNOUNCEMENTS_FILE)
    cov = pd.read_parquet(processed / COVERAGE_FILE)
    panel = pd.read_parquet(processed / FEATURES_FILE, columns=["symbol", "date", "in_universe"])
    panel = _ns(panel, "date")
    ann = _ns(ann, "date")
    ann["type"] = [event_type(t, c) for t, c in zip(ann["title"], ann["category"])]  # current rules
    home = ann.groupby("type")["category"].agg(lambda s: s.mode().iloc[0]).to_dict()  # tab each type is listed under

    segs = {c: _segment_at(panel, cov, c) for c in cov["category"].unique()}

    def covered(category: str, days: int) -> pd.Series:
        s = segs[category]
        return s["start"].notna() & (s["start"] <= panel["date"] - pd.Timedelta(days=days))

    f = pd.DataFrame({"symbol": panel["symbol"], "date": panel["date"]}, index=panel.index)
    for name, spec in cfg["counts"].items():
        types, days = spec["types"], spec["days"]
        events = ann[ann["type"].isin(types)] if types != "all" else ann
        cats = sorted({home[t] for t in types}) if types != "all" else sorted(segs)
        ok = np.logical_and.reduce([covered(c, days) for c in cats])
        f[name] = _count_in_window(panel, events, days).where(ok)

    # Results due: a results board meeting was announced within the window and no result since.
    due_days = cfg["results_due_days"]
    last = {}
    for t in ("board_results", "result"):
        e = _ns(ann[ann["type"] == t][["symbol", "date"]].drop_duplicates().assign(at=lambda x: x["date"]), "at")
        left = panel[["symbol", "date"]].reset_index().sort_values("date")
        m = pd.merge_asof(left, e.sort_values("date"), on="date", by="symbol", direction="backward")
        last[t] = m.set_index("index")["at"].reindex(panel.index)
    recent_notice = (panel["date"] - last["board_results"]).dt.days < due_days
    no_result_since = last["result"].isna() | (last["result"] < last["board_results"])
    ok = covered("Board Meetings", due_days) & covered("Financial Results", due_days)
    f["ann_results_due"] = (recent_notice & no_result_since).astype(float).where(ok)

    # Days since the last result, only when no result could be missing in between.
    fr = segs["Financial Results"]
    f["ann_days_since_result"] = (panel["date"] - last["result"]).dt.days.where(fr["start"].notna() & (fr["start"] < last["result"]))

    # How late the latest result was against the company's own habit (positive = later than usual).
    d = _ns(result_delays(ann), "date").sort_values("date")
    left = panel[["symbol", "date"]].reset_index().sort_values("date")
    m = pd.merge_asof(left, d[["symbol", "date", "delay_vs_habit"]], on="date", by="symbol", direction="backward")
    f["ann_result_delay_vs_habit"] = m.set_index("index")["delay_vs_habit"].reindex(panel.index)

    path = processed / OUTPUT_FILE
    f.to_parquet(path, index=False)
    uni = panel["in_universe"].fillna(False).astype(bool)
    share = f.loc[uni, "ann_total_30"].notna().groupby(f.loc[uni, "date"].dt.year).mean().round(2)
    log.info("Share of universe rows with a covered 30-day window, by year: %s", share.to_dict())
    log.info("Wrote %s (%d rows)", path, len(f))
    return f


def model_features() -> list[str]:
    cfg = load_config("fundamentals")["announcements"]
    return [*cfg["counts"], "ann_results_due", "ann_days_since_result", "ann_result_delay_vs_habit"]


def main() -> None:
    build()
    build_features()


if __name__ == "__main__":
    main()
