"""SBP "Financial Statements Analysis of Non-Financial Companies listed on PSX" (2014-23 sheet) -> Test B2.

The workbook gives one block of 135 items per company and year: balance sheet, profit and loss,
cash flow and ratios, taken by SBP from each company's published annual report. It has no
tickers and no publication dates, so this module

1. maps SBP company names to PSX tickers (exact match on cleaned names, then close matches) and
   checks each pair against prices: SBP's year-end share price (item V2) must agree with our
   close (rules in configs/fundamentals.yaml, sbp.mapping);
2. keeps the used items per ticker and fiscal year, dropping years SBP repeated for companies
   that did not send a report (identical assets, sales and profit to the year before);
3. dates every year from the day after the company's annual result announcement on PSX, else the
   fiscal year end + the annual lag in configs/fundamentals.yaml;
4. builds daily features (configs/fundamentals.yaml, sbp.features) as of each session.

The year SBP labels Y is the company's fiscal year that ends in Y: SBP's year-end share price
matches our June close for June companies and our December close for December companies.
SBP figures are consolidated for groups while PSX pages are not (Lucky FY2023 profit after tax:
SBP Rs 49.4bn, PSX page Rs 13.7bn), so the two sources are not mixed.

Output: data/processed/sbp_mapping.parquet, sbp_items.parquet and sbp_features.parquet.
"""

from __future__ import annotations

import difflib
import gzip
import re
from pathlib import Path

import numpy as np
import pandas as pd

from psx_ai.config import data_path, load_config
from psx_ai.features.build import FEATURES_FILE
from psx_ai.fundamentals.features import _asof, _ns, factor_at, split_factor
from psx_ai.fundamentals.psx_pages import fiscal_month
from psx_ai.knowledge.psx_company import parse_company_page
from psx_ai.logging_utils import get_logger

log = get_logger(__name__)

# Publications, oldest first. For a company-year found in several, the oldest (closest to the
# original annual report) is kept. "calendar": columns are the calendar year of the fiscal year
# end. "sbp_fy": columns are SBP fiscal years (July-June), so FY24 is June 2024 for a June
# company but December 2023 for a December company.
WORKBOOKS = [
    {"file": "archive-2005-2023.xlsx", "sheet": "2014-23", "header": 0, "years": "calendar"},
    {"file": "FSA_NFC_FY19_FY24.xlsx", "sheet": "FSA_NFCs_FY24", "header": 3, "years": "sbp_fy"},
    {"file": "FSA_NFC_FY20_FY25.xlsx", "sheet": "FSA_NFCs_FY25", "header": 3, "years": "sbp_fy"},
]
WORKBOOK_DIR = Path("external") / "sbp" / "companies"
ITEMS_FILE = "sbp_items.parquet"
MAPPING_FILE = "sbp_mapping.parquet"
OUTPUT_FILE = "sbp_features.parquet"

# Items used downstream: code -> label starts (the FY2025 file renumbered the profit lines).
ITEMS = {
    "total_assets": ("Total Assets",),
    "equity": ("C. Shareholders' Equity",),
    "noncurrent_liab": ("D. Non-Current Liabilities",),
    "current_assets": ("B. Current Assets",),
    "current_liab": ("E. Current Liabilities",),
    "sales": ("1. Sales",),
    "gross_profit": ("3. Gross profit",),
    "ebit": ("6. EBIT",),
    "fin_expense": ("7. Financial expenses",),
    "pat": ("10. Profit / (loss) after tax", "12. Profit / (loss) after tax"),
    "cash_dividends": ("11. Cash dividends", "13. Cash dividends"),
    "cfo": ("1. Net cash flows from operating activities",),
    "ordinary_capital": ("i) Ordinary shares",),
    "par_value": ("V1. Paid up value of shares",),
    "price": ("V2. Market price per share",),
    "eps": ("V3. Basic earnings per share",),
}
_MONTHS = {"Jan": 1, "Feb": 2, "Mar": 3, "Apr": 4, "May": 5, "Jun": 6, "Jul": 7, "Aug": 8, "Sep": 9, "Oct": 10,
           "Nov": 11, "Dec": 12}

_NAME = re.compile(r'quote__name">([^<]+)<')
_DROP = re.compile(r"\b(LIMITED|LTD|THE|COMPANY|CO|CORPORATION|CORP|INC|PAKISTAN|PAK|PVT|PRIVATE)\b")
_FORMERLY = re.compile(r"\((FORMERLY|FORMALLY|PREVIOUSLY)[^)]*\)?", re.I)


def clean_name(name: str) -> str:
    """Upper-case name without legal words, punctuation or 'formerly ...' notes."""
    s = _FORMERLY.sub(" ", str(name)).upper().replace("&", " AND ")
    s = re.sub(r"[^A-Z0-9 ]", " ", s)
    s = _DROP.sub(" ", s)
    return " ".join(s.split())


def item_code(label: str) -> str | None:
    """Code of a used item from its SBP label, or None."""
    label = str(label).strip()
    for code, starts in ITEMS.items():
        if label.startswith(starts):
            return code
    return None


def read_workbook(path: Path, sheet: str, header: int) -> pd.DataFrame:
    """Used items of one publication: code, name, SBP year-end month (if given), label, item, value."""
    raw = pd.read_excel(path, sheet_name=sheet, header=header)
    raw = raw.rename(columns={c: str(c).strip() for c in raw.columns})
    org = "Organization Name" if "Organization Name" in raw.columns else raw.columns[2]
    item = "Item Name" if "Item Name" in raw.columns else raw.columns[3]
    labels = [c for c in raw.columns if re.fullmatch(r"(FY)?\d{2,4}(\.0)?", c)]
    raw["code"] = raw[org].astype(str).str.extract(r"^(\d+)\s*-")[0]
    raw["name"] = raw[org].astype(str).str.replace(r"^\d+\s*-\s*", "", regex=True).str.strip()
    raw = raw[raw["code"].str.len() >= 5].copy()  # company blocks only (sector totals have short codes)
    raw["item"] = raw[item].map(item_code)
    raw = raw.dropna(subset=["item"])
    raw["sbp_month"] = raw["Financial Year End"].map(_MONTHS) if "Financial Year End" in raw.columns else np.nan
    long = raw.melt(id_vars=["code", "name", "sbp_month", "item"], value_vars=labels, var_name="label", value_name="value")
    long["label"] = long["label"].map(lambda c: int(float(str(c).replace("FY", ""))))
    long.loc[long["label"] < 100, "label"] += 2000
    long["value"] = pd.to_numeric(long["value"], errors="coerce")
    long = long.dropna(subset=["value"])
    # A company that changed its business appears once per sector; keep its first non-zero value.
    long = long.assign(zero=long["value"] == 0).sort_values("zero", kind="stable")
    nonzero = long[~long["zero"]]
    conflicts = nonzero.groupby(["code", "item", "label"])["value"].nunique().gt(1).sum()
    if conflicts:
        log.warning("SBP %s: %d values differ between the sector blocks of one company; the first is kept", path.name, conflicts)
    return long.drop_duplicates(["code", "item", "label"]).drop(columns="zero")


def fy_shift(sbp_fy: pd.DataFrame, calendar: pd.DataFrame, months: pd.Series) -> pd.Series:
    """Per company: 0 if SBP fiscal year N ends in calendar year N, 1 if it ends in N - 1.

    From SBP's own year-end month where given (a year ending after June falls in the next SBP
    fiscal year); otherwise from which shift makes profit after tax equal the calendar-year
    publication in overlapping years (at least two equal years, and no tie).
    """
    shift = (months > 6).astype(int)
    a = sbp_fy[sbp_fy["item"] == "pat"][["code", "label", "value"]]
    b = calendar[calendar["item"] == "pat"][["code", "label", "value"]].rename(columns={"value": "cal"})
    votes = {}
    for k in (0, 1):
        m = a.assign(label=a["label"] - k).merge(b, on=["code", "label"])
        votes[k] = ((m["value"] - m["cal"]).abs() <= 1).groupby(m["code"]).sum()
    v = pd.DataFrame(votes).reindex(columns=[0, 1]).fillna(0)
    sure = (v.max(axis=1) >= 2) & (v[0] != v[1])
    inferred = (v[1] > v[0]).astype(int)[sure]
    both = shift.index.intersection(inferred.index)
    agree = (shift[both] == inferred[both]).mean() if len(both) else float("nan")
    log.info("SBP fiscal-year shift: %d companies from SBP's month, %d more inferred from overlaps; "
             "where both exist they agree %.1f%% (%d companies)", len(shift),
             len(inferred.index.difference(shift.index)), 100 * agree, len(both))
    return shift.combine_first(inferred)


def read_all(root: Path) -> pd.DataFrame:
    """All publications in one table keyed by the calendar year of the fiscal year end (oldest kept)."""
    parts = [(read_workbook(root / w["file"], w["sheet"], w["header"]).assign(rank=i), w["years"])
             for i, w in enumerate(WORKBOOKS) if (root / w["file"]).exists()]
    calendar = pd.concat([p for p, kind in parts if kind == "calendar"], ignore_index=True)
    fy_parts = [p for p, kind in parts if kind == "sbp_fy"]
    long = calendar
    months = pd.Series(dtype=float)
    if fy_parts:
        sbp_fy = pd.concat(fy_parts, ignore_index=True)
        months = sbp_fy.dropna(subset=["sbp_month"]).groupby("code")["sbp_month"].agg(lambda s: s.mode().iloc[0])
        shift = fy_shift(sbp_fy, calendar, months)
        sbp_fy = sbp_fy.assign(shift=sbp_fy["code"].map(shift)).dropna(subset=["shift"])
        sbp_fy["label"] = sbp_fy["label"] - sbp_fy["shift"].astype(int)
        long = pd.concat([calendar, sbp_fy.drop(columns="shift")], ignore_index=True)
    long = long.sort_values("rank", kind="stable").drop_duplicates(["code", "item", "label"], keep="first")
    long = long.rename(columns={"label": "year"})
    long["sbp_month"] = long["code"].map(months)
    long["name"] = long["code"].map(long.sort_values("rank", kind="stable").groupby("code")["name"].last())  # latest name
    log.info("SBP: %d companies, years %d-%d, from %d publications", long["code"].nunique(), long["year"].min(),
             long["year"].max(), len(parts))
    return long.sort_values(["code", "year", "item"]).reset_index(drop=True)


def psx_names(raw_psx: Path) -> pd.DataFrame:
    """Full company names and fiscal year-end month from PSX pages (current and archived)."""
    rows = []

    def add(symbol: str, text: str) -> None:
        m = _NAME.search(text)
        if not m:
            return
        try:
            month = fiscal_month((parse_company_page(text).get("profile") or {}).get("fiscal_year_end"))
        except Exception:  # a damaged page still gives its name
            month = None
        rows.append((symbol, m.group(1).strip(), month))

    for folder in sorted(p for p in (raw_psx / "company_pages").iterdir() if p.is_dir()):
        for f in folder.glob("*.html"):
            add(folder.name, f.read_text(encoding="utf-8", errors="ignore"))
    for folder in sorted(p for p in (raw_psx / "company_snapshots").iterdir() if p.is_dir()):
        files = sorted(folder.glob("*.html.gz"))
        for f in {files[0], files[-1]} if files else ():
            add(folder.name, gzip.open(f, "rt", encoding="utf-8", errors="ignore").read())
    names = pd.DataFrame(rows, columns=["symbol", "psx_name", "fy_month"])
    names["clean"] = names["psx_name"].map(clean_name)
    return names


def candidate_matches(sbp: pd.DataFrame, names: pd.DataFrame, cutoff: float = 0.85) -> pd.DataFrame:
    """Ticker per SBP company: exact cleaned-name match, else the closest name above ``cutoff``."""
    by_clean = names.groupby("clean")["symbol"].agg(lambda s: sorted(set(s)))
    pool = list(by_clean.index)
    rows = []
    for code, name in sbp.drop_duplicates("code")[["code", "name"]].itertuples(index=False):
        c = clean_name(name)
        if c in by_clean.index and len(by_clean[c]) == 1:
            rows.append((code, name, by_clean[c][0], "exact", 1.0))
            continue
        close = difflib.get_close_matches(c, pool, n=1, cutoff=cutoff)
        if close and len(by_clean[close[0]]) == 1:
            score = difflib.SequenceMatcher(None, c, close[0]).ratio()
            rows.append((code, name, by_clean[close[0]][0], "close", round(score, 3)))
    return pd.DataFrame(rows, columns=["code", "sbp_name", "symbol", "how", "score"])


def price_check(cands: pd.DataFrame, long: pd.DataFrame, eod: pd.DataFrame) -> pd.DataFrame:
    """For every candidate and possible year-end month: years compared and share within 10% of our close.

    SBP's item V2 is the share price at the fiscal year end; our close is the last one in the
    10 days up to that date.
    """
    price = long[long["item"] == "price"][["code", "year", "value"]].rename(columns={"value": "sbp_price"})
    price = price[price["sbp_price"] > 0].merge(cands[["code", "symbol"]], on="code")
    closes = eod[["symbol", "date", "close"]].assign(date=lambda x: x["date"].astype("datetime64[ns]")).sort_values("date")
    out = []
    for month in (3, 6, 9, 12):
        p = price.assign(month=month)
        p["fy_end"] = (pd.to_datetime(dict(year=p["year"], month=p["month"], day=1)) + pd.offsets.MonthEnd(0)).astype("datetime64[ns]")
        m = pd.merge_asof(p.sort_values("fy_end"), closes, left_on="fy_end", right_on="date", by="symbol",
                          direction="backward", tolerance=pd.Timedelta(days=10)).dropna(subset=["close"])
        m["ok"] = (m["close"] / m["sbp_price"] - 1).abs() <= 0.10
        out.append(m.groupby("code").agg(price_years=("ok", "size"), price_agree=("ok", "mean")).reset_index().assign(month=month))
    return pd.concat(out, ignore_index=True)


def build_mapping(long: pd.DataFrame, names: pd.DataFrame, eod: pd.DataFrame, rules: dict) -> pd.DataFrame:
    """Accepted SBP code -> ticker pairs with the fiscal year-end month (see module docstring)."""
    cands = candidate_matches(long, names, rules["name_cutoff"])
    checks = price_check(cands, long, eod)
    page_month = names.dropna(subset=["fy_month"]).groupby("symbol")["fy_month"].agg(lambda s: int(s.mode().iloc[0]))
    sbp_month = long.dropna(subset=["sbp_month"]).groupby("code")["sbp_month"].first()
    # Year-end month: the PSX page, else SBP's own column, else the month where prices agree best.
    cands["page_month"] = cands["symbol"].map(page_month).fillna(cands["code"].map(sbp_month))
    best = checks.sort_values(["price_agree", "price_years"], ascending=False).drop_duplicates("code")
    m = cands.merge(best.rename(columns={"month": "best_month"}), on="code", how="left")
    on_page = checks.rename(columns={"month": "page_month", "price_years": "page_years", "price_agree": "page_agree"})
    m = m.merge(on_page, on=["code", "page_month"], how="left")
    use_page = m["page_month"].notna()
    m["fy_month"] = m["page_month"].where(use_page, m["best_month"])
    m["price_years"] = m["page_years"].where(use_page, m["price_years"])
    m["price_agree"] = m["page_agree"].where(use_page, m["price_agree"])
    # A close name needs prices to confirm it; an exact name is kept unless prices contradict it.
    years, agree = m["price_years"].fillna(0), m["price_agree"]
    confirmed = (years >= rules["min_price_years"]) & (agree >= rules["min_price_agree"])
    contradicted = ((years >= rules["min_price_years"]) & (agree < rules["exact_min_price_agree"])) | ((years >= 1) & (agree == 0))
    m["accepted"] = confirmed | ((m["how"] == "exact") & ~contradicted)
    # One SBP company per ticker: the exact name first, then the better price agreement.
    m = m.sort_values(["accepted", "how", "price_agree"], ascending=[False, False, False])
    m.loc[m.duplicated("symbol"), "accepted"] = False
    return m[["code", "sbp_name", "symbol", "how", "score", "fy_month", "price_years", "price_agree", "accepted"]]


def company_years(long: pd.DataFrame, mapping: pd.DataFrame) -> pd.DataFrame:
    """One row per ticker and fiscal year with the used items; repeated (non-responding) years dropped."""
    keep = mapping[mapping["accepted"]][["code", "symbol", "fy_month"]]
    sub = long.merge(keep, on="code")
    w = sub.pivot_table(index=["symbol", "fy_month", "year"], columns="item", values="value", aggfunc="first").reset_index()
    w.columns.name = None
    w = w.sort_values(["symbol", "year"]).reset_index(drop=True)
    key = ["total_assets", "sales", "pat"]
    prev = w.groupby("symbol")[key].shift()
    repeated = (w[key] == prev).all(axis=1) & prev.notna().all(axis=1)
    log.info("SBP: dropped %d repeated company-years", int(repeated.sum()))
    w = w[~repeated].copy()
    w["fy_month"] = w["fy_month"].astype(int)
    w["year"] = w["year"].astype(int)
    first = pd.to_datetime(pd.DataFrame({"year": w["year"], "month": w["fy_month"], "day": 1}))
    w["period_end"] = (first + pd.offsets.MonthEnd(0)).astype("datetime64[ns]")
    w["shares_k"] = (w["ordinary_capital"] / w["par_value"]).where(w["par_value"] > 0)  # thousands of shares
    return w


def annual_result_dates(ann: pd.DataFrame) -> pd.DataFrame:
    """Earliest annual result announcement per ticker and fiscal year end."""
    from psx_ai.fundamentals.announcements import result_kind
    from psx_ai.fundamentals.psx_pages import result_period

    r = ann[ann["type"] == "result"].copy()
    r = r[r["title"].map(result_kind) == "annual"]
    ends = r["title"].map(result_period)
    plausible = [e is not None and d - pd.Timedelta(days=400) < e < d for e, d in zip(ends, r["date"])]
    r["period_end"] = pd.to_datetime(ends.where(plausible), errors="coerce").astype("datetime64[ns]")
    r = r.dropna(subset=["period_end"])
    return r.groupby(["symbol", "period_end"], as_index=False)["date"].min().rename(columns={"date": "announced"})


def assign_known_dates(years: pd.DataFrame, announced: pd.DataFrame, lag_days: int) -> pd.DataFrame:
    """known_date: the day after the annual result announcement, else period end + lag_days."""
    out = years.merge(_ns(announced, "announced"), on=["symbol", "period_end"], how="left")
    lag = out["period_end"] + pd.Timedelta(days=lag_days)
    out["known_date"] = (out["announced"] + pd.Timedelta(days=1)).fillna(lag)
    out["date_source"] = np.where(out["announced"].notna(), "announcement", "assumed_lag")
    return out


RATIOS = ["sbp_roe", "sbp_roa", "sbp_gross_margin", "sbp_cfo_assets", "sbp_liab_assets", "sbp_current_ratio",
          "sbp_interest_cover", "sbp_sales_growth", "sbp_profit_growth", "sbp_margin_change"]


def ratios(y: pd.DataFrame) -> pd.DataFrame:
    """Per-year ratios that need no price; growth only against the previous consecutive year."""
    y = y.sort_values(["symbol", "year"]).copy()
    assets = y["total_assets"].where(y["total_assets"] > 0)
    sales = y["sales"].where(y["sales"] > 0)
    y["sbp_roe"] = y["pat"] / y["equity"].where(y["equity"] > 0)
    y["sbp_roa"] = y["pat"] / assets
    y["sbp_gross_margin"] = y["gross_profit"] / sales
    y["sbp_cfo_assets"] = y["cfo"] / assets
    y["sbp_liab_assets"] = (y["noncurrent_liab"] + y["current_liab"]) / assets
    y["sbp_current_ratio"] = y["current_assets"] / y["current_liab"].where(y["current_liab"] > 0)
    y["sbp_interest_cover"] = y["ebit"] / y["fin_expense"].where(y["fin_expense"] > 0)
    g = y.groupby("symbol")
    consecutive = (y["year"] - g["year"].shift()) == 1
    prev_sales, prev_pat, prev_margin = g["sales"].shift(), g["pat"].shift(), g["sbp_gross_margin"].shift()
    y["sbp_sales_growth"] = ((y["sales"] - prev_sales) / prev_sales.where(prev_sales > 0)).where(consecutive)
    y["sbp_profit_growth"] = ((y["pat"] - prev_pat) / prev_pat.abs().where(prev_pat != 0)).where(consecutive)
    y["sbp_margin_change"] = (y["sbp_gross_margin"] - prev_margin).where(consecutive)
    return y


def latest_known(years: pd.DataFrame) -> pd.DataFrame:
    """Rows in known_date order that never step back to an older fiscal year."""
    y = years.sort_values(["symbol", "known_date", "year"])
    newest = y.groupby("symbol")["year"].cummax()
    return y[y["year"] == newest].drop_duplicates(["symbol", "known_date"], keep="last")


def build() -> pd.DataFrame:
    from psx_ai.fundamentals.announcements import ANNOUNCEMENTS_FILE

    cfg = load_config("fundamentals")
    processed = data_path("processed")
    long = read_all(data_path("raw").parent / WORKBOOK_DIR)
    names = psx_names(data_path("raw") / "psx")
    eod = pd.read_parquet(processed / "eod_equities.parquet", columns=["symbol", "date", "close"])
    mapping = build_mapping(long, names, eod, cfg["sbp"]["mapping"])
    mapping.to_parquet(processed / MAPPING_FILE, index=False)
    log.info("SBP mapping: %d of %d companies accepted (%s)", int(mapping["accepted"].sum()), long["code"].nunique(),
             mapping[mapping["accepted"]]["how"].value_counts().to_dict())

    ann = _ns(pd.read_parquet(processed / ANNOUNCEMENTS_FILE), "date")
    years = assign_known_dates(company_years(long, mapping), annual_result_dates(ann), cfg["psx_pages"]["lag_days"]["annual"])
    years = ratios(years)
    years.to_parquet(processed / ITEMS_FILE, index=False)
    log.info("SBP company-years: %d for %d tickers; known dates: %s", len(years), years["symbol"].nunique(),
             years["date_source"].value_counts().to_dict())
    return years


def build_features() -> pd.DataFrame:
    cfg = load_config("fundamentals")["sbp"]
    processed = data_path("processed")
    years = pd.read_parquet(processed / ITEMS_FILE)
    actions = pd.read_parquet(processed / "corporate_actions.parquet")
    panel = _ns(pd.read_parquet(processed / FEATURES_FILE, columns=["symbol", "date", "close", "in_universe"]), "date")

    factors = split_factor(actions)
    years = years.assign(f_fy=factor_at(years, factors, "period_end", "f_fy"))
    cols = ["year", "period_end", "pat", "equity", "shares_k", "f_fy", *RATIOS]
    m = _asof(panel.reset_index(), latest_known(years), "known_date", cols).set_index("index").reindex(panel.index)

    age = (panel["date"] - m["period_end"]).dt.days
    fresh = age <= cfg["max_age_days"]
    f_now = factor_at(panel, factors, "date", "f_now")
    # Shares at the fiscal year end carried to today with the split factors (Rs thousand market cap).
    mcap = panel["close"] * m["shares_k"] * m["f_fy"] / f_now
    mcap = mcap.where(mcap > 0)
    f = pd.DataFrame({"symbol": panel["symbol"], "date": panel["date"]}, index=panel.index)
    f["sbp_ey"] = m["pat"] / mcap
    f["sbp_bm"] = m["equity"] / mcap
    for c in RATIOS:
        f[c] = m[c]
    names = list(cfg["features"])
    f[names] = f[names].where(fresh, axis=0)
    f["sbp_age_days"] = age.where(fresh)

    uni = panel["in_universe"].fillna(False).astype(bool)
    for c in names:
        f[f"{c}_rank"] = f[c].where(uni).groupby(f["date"]).rank(pct=True)
    path = processed / OUTPUT_FILE
    f.to_parquet(path, index=False)
    share = f.loc[uni, "sbp_roa"].notna().groupby(f.loc[uni, "date"].dt.year).mean().round(2)
    log.info("Share of universe rows with SBP data, by year: %s", share.to_dict())
    log.info("Wrote %s (%d rows)", path, len(f))
    return f


def model_features() -> list[str]:
    return [f"{c}_rank" for c in load_config("fundamentals")["sbp"]["features"]]


def main() -> None:
    build()
    build_features()


if __name__ == "__main__":
    main()
