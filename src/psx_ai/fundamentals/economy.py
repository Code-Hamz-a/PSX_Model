"""Economy features (Test E): SBP monetary policy statements (rate and tone), T-bill yields, reserves.

Sources (downloaded by psx-download-external, all from SBP):
- data/external/sbp/monetary_policy/*.pdf: monetary policy statements and decisions. The text
  gives the decision date, the policy rate after the decision and the wording used for the tone;
- data/external/sbp/economic_data/tb.xlsx: T-bill auction results (cut-off yields);
- data/external/sbp/economic_data/Forex_Arch.xlsx: weekly liquid FX reserves held by SBP.

Tone is a dictionary score (no paid service, nothing trained): (hawkish - dovish) / (hawkish +
dovish) phrase counts in the first pages of the statement, with the phrase lists below.

Timing: a statement is used from the PSX session after its date (decisions are announced around
or after the close). T-bill yields enter the session after the auction; weekly reserves seven
days after the week end, when SBP publishes them.

Stock exposure: for each stock, the slope of its return in excess of the market on the first
session after a decision on the size of the rate change (last ``sens_events`` decisions, at least
``sens_min_events`` with a change), times the latest change while it is recent.

Output: data/processed/mps_statements.parquet and economy_features.parquet.
"""

from __future__ import annotations

import re
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd

from psx_ai.config import data_path, load_config
from psx_ai.features.build import FEATURES_FILE
from psx_ai.fundamentals.features import _ns
from psx_ai.fundamentals.international import before
from psx_ai.logging_utils import get_logger

log = get_logger(__name__)

MPS_DIR = Path("external") / "sbp" / "monetary_policy"
ECON_DIR = Path("external") / "sbp" / "economic_data"
STATEMENTS_FILE = "mps_statements.parquet"
OUTPUT_FILE = "economy_features.parquet"

HAWKISH = ["inflationary pressure", "upside risk", "tighten", "tightening", "raise the policy rate", "increase the policy rate",
           "increase in the policy rate", "elevated", "vigilant", "overheating", "higher inflation", "rising inflation",
           "inflation expectations", "depreciation", "pressure on the external", "real interest rate"]
DOVISH = ["ease", "easing", "cut the policy rate", "reduce the policy rate", "reduction in the policy rate", "lower the policy rate",
          "downside risk", "disinflation", "declining inflation", "decline in inflation", "inflation has declined", "moderat",
          "support growth", "supporting growth", "accommodative", "slowdown", "subdued", "favourable", "favorable"]

_MONTH = r"(January|February|March|April|May|June|July|August|September|October|November|December)"
_DATES = [
    re.compile(rf"(?:Monetary Policy Statement|MONETARY POLICY DECISION|Monetary Policy Decision)\s+{_MONTH}\s+(\d{{1,2}}),?\s+(\d{{4}})", re.I),
    re.compile(rf"(?:Monetary Policy Statement|MONETARY POLICY DECISION|Monetary Policy Decision)\s+(\d{{1,2}})(?:st|nd|rd|th)?\s+{_MONTH},?\s+(\d{{4}})", re.I),
    re.compile(rf"meeting (?:held )?on (\d{{1,2}})(?:st|nd|rd|th)? {_MONTH},? (\d{{4}})", re.I),
    re.compile(rf"meeting (?:held )?on {_MONTH} (\d{{1,2}}),? (\d{{4}})", re.I),
]
# The window may cross decimal points ("from 8.5 percent to 8.0 percent") but not a sentence end.
# "Ceiling rate" covers May 2015, when SBP cut the corridor ceiling and introduced the target rate.
_RATE = re.compile(r"(?:policy|discount|ceiling)\s+(?:\(\w+\)\s+)?rate(?:[^.]|\.(?=\d)){0,90}?\b(?:to|at)\s+(\d{1,2}(?:\.\d{1,2})?)\s*(?:percent|per cent|%)", re.I)
_FROM_TO = re.compile(r"(?:policy|discount|ceiling)\s+(?:\(\w+\)\s+)?rate(?:[^.]|\.(?=\d)){0,90}?\bfrom\s+(\d{1,2}(?:\.\d{1,2})?)\s*(?:percent|per cent|%)\s+to\s+(\d{1,2}(?:\.\d{1,2})?)\s*(?:percent|per cent|%)", re.I)
_DECISION = re.compile(r"decid|decision|committee has|board of directors has", re.I)
# Statements that give only the step ("decided to decrease the policy rate by 50 bps").
_STEP = re.compile(r"\b(raise|increase|hike|cut|reduce|decrease|lower)\w*\s+the\s+(?:SBP\s+)?policy\s+rate\s+by\s+(\d{2,4})\s*(?:bps|basis points)", re.I)
_FILE_MONTH = re.compile(r"(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*[-_]+(?:\d{1,2}[-_]+)?(20\d\d|\d\d)\b", re.I)


def is_statement(name: str) -> bool:
    """English policy statements and decisions; not the data compendiums or Urdu versions."""
    n = name.lower()
    return (n.startswith(("mps", "mpd", "monetary_policy_statement")) and "compendium" not in n and "mpic" not in n
            and "urdu" not in n)


def statement_date(text: str, filename: str) -> tuple[pd.Timestamp | None, str]:
    """Decision date from the text; else the last day of the month in the file name (later, so safe)."""
    head = re.sub(r"\s+", " ", text[:4000])
    for i, pat in enumerate(_DATES):
        m = pat.search(head)
        if m:
            g = m.groups()
            month, day, year = (g[0], g[1], g[2]) if i in (0, 3) else (g[1], g[0], g[2])
            ts = pd.to_datetime(f"{day} {month} {year}", errors="coerce")
            if pd.notna(ts):
                return ts, "text"
    m = _FILE_MONTH.search(filename)
    if m:
        year = int(m.group(2)) + (2000 if len(m.group(2)) == 2 else 0)
        ts = pd.to_datetime(f"1 {m.group(1)} {year}", errors="coerce")
        if pd.notna(ts):
            return ts + pd.offsets.MonthEnd(0), "file_month_end"
    return None, "none"


def _decision_match(pattern: re.Pattern, text: str) -> re.Match | None:
    """First match in a decision sentence (decided / decision within 200 characters before), else the first match."""
    flat = re.sub(r"\s+", " ", text)
    matches = list(pattern.finditer(flat))
    for m in matches:
        if _DECISION.search(flat[max(0, m.start() - 200): m.start()]):
            return m
    return matches[0] if matches else None


def policy_rate(text: str) -> float | None:
    """Policy rate after the decision, in percent."""
    m = _decision_match(_RATE, text)
    return float(m.group(1)) if m else None


def explicit_change(text: str) -> float | None:
    """Change stated as 'from X percent to Y percent', in percentage points."""
    m = _decision_match(_FROM_TO, text)
    return round(float(m.group(2)) - float(m.group(1)), 4) if m else None


def rate_step(text: str) -> float | None:
    """Signed change in percentage points when the statement gives only the step."""
    m = _decision_match(_STEP, text)
    if not m:
        return None
    sign = 1 if m.group(1).lower() in ("raise", "increase", "hike") else -1
    return sign * int(m.group(2)) / 100


def tone(text: str) -> tuple[float | None, int, int]:
    low = re.sub(r"\s+", " ", text.lower())
    h = sum(low.count(p) for p in HAWKISH)
    d = sum(low.count(p) for p in DOVISH)
    return ((h - d) / (h + d) if h + d else None), h, d


def read_statements(folder: Path, pages: int = 3) -> pd.DataFrame:
    import pypdfium2 as pdfium

    rows = []
    for f in sorted(folder.glob("*.pdf")):
        if not is_statement(f.name):
            continue
        try:
            doc = pdfium.PdfDocument(str(f))
            text = "\n".join(doc[i].get_textpage().get_text_range() for i in range(min(len(doc), pages)))
        except Exception as exc:  # a damaged file should not stop the build
            log.warning("Skipping %s: %s", f.name, exc)
            continue
        date, how = statement_date(text, f.name)
        t, h, d = tone(text)
        rows.append({"file": f.name, "date": date, "date_from": how, "policy_rate": policy_rate(text),
                     "step": rate_step(text), "stated_change": explicit_change(text), "tone": t, "hawkish": h,
                     "dovish": d, "words": len(text.split())})
    s = pd.DataFrame(rows).dropna(subset=["date"]).sort_values(["date", "date_from"])
    # One statement per date (some are saved twice); prefer the one dated from its own text.
    s = s.drop_duplicates("date", keep="first").reset_index(drop=True)
    # A statement that gives only the step: the previous rate plus the step.
    s["rate_from"] = np.where(s["policy_rate"].notna(), "level", None)
    for i in s.index[s["policy_rate"].isna() & s["step"].notna()]:
        prev = s.loc[: i - 1, "policy_rate"].dropna()
        if len(prev):
            s.loc[i, "policy_rate"] = prev.iloc[-1] + s.loc[i, "step"]
            s.loc[i, "rate_from"] = "previous + step"
    # The stated change ("from X to Y") when given, else the step, else the difference of levels.
    # Long semi-annual reports that restate earlier decisions give no rate: no change on that date.
    s["rate_change"] = s["stated_change"].fillna(s["step"]).fillna(s["policy_rate"].ffill().diff())
    s.loc[s["policy_rate"].isna() & s["stated_change"].isna() & s["step"].isna(), "rate_change"] = 0.0
    return s


def tbill_yields(path: Path) -> pd.DataFrame:
    """Auction date and 6-month cut-off yield (percent), old and new SBP formats combined."""
    new = pd.read_excel(path, sheet_name="New Detailed Format", header=None)
    new = new[new[1].astype(str).str.strip().eq("6-Month")]
    new = pd.DataFrame({"date": pd.to_datetime(new[3], errors="coerce"), "tbill_6m": pd.to_numeric(new[15], errors="coerce") * 100})
    old = pd.read_excel(path, sheet_name="Old Format", header=None)
    old = pd.DataFrame({"date": pd.to_datetime(old[1], errors="coerce"), "tbill_6m": pd.to_numeric(old[5], errors="coerce") * 100})
    out = pd.concat([old[old["date"] < new["date"].min()], new]).dropna()
    out = out[out["date"].between("1995-01-01", "2030-12-31")]  # stray cells parse as impossible dates
    out["date"] = out["date"].astype("datetime64[ns]")
    return out[(out["tbill_6m"] > 0) & (out["tbill_6m"] < 40)].sort_values("date")


def _week_end(cell) -> pd.Timestamp | None:
    """Week-end date; some cells are text with a footnote mark ('04-Feb-2113/' = 4 Feb 2021, note 13)."""
    if isinstance(cell, (pd.Timestamp, datetime)):
        return pd.Timestamp(cell)
    m = re.match(r"^\s*(\d{1,2}-[A-Za-z]{3}-\d{2})(?:\d+/)?\s*$", str(cell))
    return pd.to_datetime(m.group(1), format="%d-%b-%y", errors="coerce") if m else None


def weekly_reserves(path: Path, publication_lag_days: int) -> pd.DataFrame:
    w = pd.read_excel(path, sheet_name="Week-end", header=None)
    w = pd.DataFrame({"week_end": pd.to_datetime(w[1].map(_week_end), errors="coerce"),
                      "sbp_reserves": pd.to_numeric(w[2], errors="coerce")}).dropna()
    w = w[w["week_end"].between("2005-01-01", "2030-12-31")]
    w["week_end"] = w["week_end"].astype("datetime64[ns]")
    w = w.sort_values("week_end")
    w["reserves_chg_13w"] = w["sbp_reserves"] / w["sbp_reserves"].shift(13) - 1
    w["date"] = w["week_end"] + pd.Timedelta(days=publication_lag_days)
    return w


def rate_sensitivity(panel: pd.DataFrame, events: pd.DataFrame, n_events: int, min_events: int) -> pd.DataFrame:
    """Per stock and event: slope of next-session excess return on the rate change, from earlier events.

    ``panel``: symbol, date, ret_1, mkt_ret_1. ``events``: date, rate_change (bps not needed).
    Returns (symbol, known, sens) rows: ``known`` is the reaction session, when the slope including
    that event can first be used.
    """
    cal = np.sort(panel["date"].unique())
    ev = events.dropna(subset=["rate_change"]).copy()
    idx = np.searchsorted(cal, ev["date"].to_numpy(dtype="datetime64[ns]"), side="right")
    ev = ev[idx < len(cal)].assign(react=cal[idx[idx < len(cal)]])
    r = panel.assign(excess=panel["ret_1"] - panel["mkt_ret_1"])[["symbol", "date", "excess"]]
    r = r.merge(ev[["react", "rate_change"]], left_on="date", right_on="react").sort_values(["symbol", "date"])
    r["xy"], r["xx"] = r["excess"] * r["rate_change"], r["rate_change"] ** 2
    g = r.groupby("symbol")
    sxy = g["xy"].transform(lambda s: s.rolling(n_events, min_periods=1).sum())
    sxx = g["xx"].transform(lambda s: s.rolling(n_events, min_periods=1).sum())
    moves = g["rate_change"].transform(lambda s: (s != 0).astype(int).rolling(n_events, min_periods=1).sum())
    r["sens"] = (sxy / sxx.where(sxx > 0)).where(moves >= min_events)
    return r[["symbol", "date", "sens"]].rename(columns={"date": "known"})


def build_features() -> pd.DataFrame:
    cfg = load_config("fundamentals")["economy"]
    raw = data_path("raw").parent
    processed = data_path("processed")
    s = read_statements(raw / MPS_DIR)
    s.to_parquet(processed / STATEMENTS_FILE, index=False)
    known = s[s["date"] >= "2013-01-01"]
    log.info("MPS statements: %d (dated from text: %d); with a policy rate: %d; with a tone: %d", len(s),
             int((s["date_from"] == "text").sum()), int(s["policy_rate"].notna().sum()), int(s["tone"].notna().sum()))
    log.info("Since 2013: %d statements, policy rate found in %d", len(known), int(known["policy_rate"].notna().sum()))

    panel = _ns(pd.read_parquet(processed / FEATURES_FILE, columns=["symbol", "date", "ret_1", "mkt_ret_1", "in_universe"]), "date")
    cal = pd.DataFrame({"date": sorted(panel["date"].unique())})
    st = s.assign(rate=s["policy_rate"].ffill(), tone_chg=s["tone"] - s["tone"].shift(), mps_date=s["date"])
    for col, name in [("rate", "econ_policy_rate"), ("tone", "econ_mps_tone"), ("tone_chg", "econ_mps_tone_chg"),
                      ("rate_change", "last_change"), ("mps_date", "last_mps")]:
        cal[name] = before(cal["date"], st[["date", col]].rename(columns={col: "v"}), "v")
    rate_then = before(cal["date"] - pd.Timedelta(days=cfg["rate_change_days"]), st[["date", "rate"]].rename(columns={"rate": "v"}), "v")
    cal["econ_rate_chg_180"] = cal["econ_policy_rate"] - rate_then
    cal["econ_days_since_mps"] = (cal["date"] - pd.to_datetime(cal["last_mps"])).dt.days

    tb = tbill_yields(raw / ECON_DIR / "tb.xlsx")
    cal["econ_tbill_6m"] = before(cal["date"], tb.rename(columns={"tbill_6m": "v"}), "v")
    cal["econ_tbill_minus_policy"] = cal["econ_tbill_6m"] - cal["econ_policy_rate"]
    res = weekly_reserves(raw / ECON_DIR / "Forex_Arch.xlsx", cfg["reserves_lag_days"])
    cal["econ_reserves_chg_13w"] = before(cal["date"], res[["date", "reserves_chg_13w"]].rename(columns={"reserves_chg_13w": "v"}), "v", exact=True)

    df = panel.merge(cal, on="date", how="left")
    sens = rate_sensitivity(panel, s[["date", "rate_change"]], cfg["sens_events"], cfg["sens_min_events"])
    m = pd.merge_asof(df[["symbol", "date"]].reset_index().sort_values("date"), _ns(sens, "known").sort_values("known"),
                      left_on="date", right_on="known", by="symbol", direction="backward").set_index("index").reindex(df.index)
    f = df[["symbol", "date"]].copy()
    f["econ_rate_sens"] = m["sens"]
    recent = df["econ_days_since_mps"] <= cfg["impact_days"]
    f["econ_rate_impact"] = (m["sens"] * df["last_change"]).where(recent, 0.0).where(m["sens"].notna())
    for name in cfg["features"]:
        if name not in f.columns:
            f[name] = df[name]

    f.to_parquet(processed / OUTPUT_FILE, index=False)
    uni = df["in_universe"].fillna(False).astype(bool)
    log.info("Share of universe rows with each feature: %s", f.loc[uni, list(cfg["features"])].notna().mean().round(2).to_dict())
    return f


def model_features() -> list[str]:
    return list(load_config("fundamentals")["economy"]["features"])


def main() -> None:
    build_features()


if __name__ == "__main__":
    main()
