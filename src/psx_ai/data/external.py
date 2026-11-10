"""Download free fundamental, economic, world, weather and news-tone data into data/external.

    psx-download-external                 # every source except the slow ones
    psx-download-external --all           # everything (Wayback takes hours)
    psx-download-external --only wayback  # one source; safe to stop and re-run

Files are stored as published, plus tidy parquet tables for API sources. data/external/manifest/
records what each source returned, so a source that is down or refuses access is reported rather
than silently missing. A refused request (403) is never worked around: ask the publisher instead.

Terms of each source apply, and a public or commercial product needs them checked first.
"""

from __future__ import annotations

import argparse
import gzip
import json
import re
import time
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Callable
from urllib.parse import unquote

import pandas as pd
import requests

from psx_ai.config import data_path, load_config
from psx_ai.logging_utils import get_logger

log = get_logger("psx_ai.external")

MANIFEST = "manifest"
RETRY_STATUS = {429, 500, 502, 503, 504}
REFRESH_DAYS = 7  # re-download a published file only when the saved copy is older than this


def cfg() -> dict:
    return load_config("data")["external"]


def _session() -> requests.Session:
    s = requests.Session()
    s.headers["User-Agent"] = cfg()["user_agent"]
    return s


def _get(session: requests.Session, url: str, *, params: dict | None = None, timeout: int = 90,
         retries: int = 3, backoff: float = 20.0) -> requests.Response:
    """GET with a pause and retry on rate limits and server errors; other statuses are returned."""
    for attempt in range(retries + 1):
        try:
            resp = session.get(url, params=params, timeout=timeout)
            if resp.status_code not in RETRY_STATUS or attempt == retries:
                return resp
        except requests.RequestException:
            if attempt == retries:
                raise
        time.sleep(backoff * (attempt + 1))
    raise AssertionError("unreachable")


# ---------- manifest ----------
def _record(source: str, **fields) -> None:
    """One file per source, so sources can run at the same time in separate processes."""
    path = data_path("external") / MANIFEST / f"{source.replace('/', '_')}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    record = {"source": source, **fields, "updated": datetime.now(timezone.utc).isoformat(timespec="seconds")}
    path.write_text(json.dumps(record, indent=2), encoding="utf-8")


def _save_table(rows: list[dict] | pd.DataFrame, folder: str, name: str) -> Path:
    path = data_path("external") / folder / f"{name}.parquet"
    path.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows).to_parquet(path, index=False)
    return path


# ---------- published files: SBP and others ----------
def discover_links(page_html: str, extensions: list[str]) -> list[str]:
    """Absolute links to documents with the given extensions, without duplicates, in page order."""
    pattern = rf'href=["\'](https?://[^"\']+\.(?:{"|".join(extensions)}))(?:\?[^"\']*)?["\']'
    return list(dict.fromkeys(re.findall(pattern, page_html, flags=re.I)))


def _file_name(url: str) -> str:
    return re.sub(r"[^\w.\-()]+", "_", unquote(url.split("?")[0].rsplit("/", 1)[-1]))


def _is_fresh(path: Path) -> bool:
    return path.exists() and path.stat().st_size > 0 and (time.time() - path.stat().st_mtime) < REFRESH_DAYS * 86400


def _download_files(session, urls: list[str], folder: Path, delay: float, immutable: bool = False,
                    save_as: str | None = None) -> dict:
    """Save each file. Immutable documents (past statements, bulletins) are never fetched twice."""
    folder.mkdir(parents=True, exist_ok=True)
    result = {"saved": 0, "kept": 0, "bytes": 0, "failed": {}}
    for url in urls:
        target = folder / (save_as or _file_name(url))
        if _is_fresh(target) or (immutable and target.exists() and target.stat().st_size > 0):
            result["kept"] += 1
            result["bytes"] += target.stat().st_size
            continue
        try:
            resp = _get(session, url, timeout=180)
        except requests.RequestException as exc:
            result["failed"][url] = type(exc).__name__
            continue
        # A few sites answer missing files with their normal HTML page and status 200.
        if resp.status_code != 200 or resp.headers.get("content-type", "").startswith("text/html"):
            result["failed"][url] = resp.status_code if resp.status_code != 200 else "html page instead of a file"
        else:
            target.write_bytes(resp.content)
            result["saved"] += 1
            result["bytes"] += len(resp.content)
        time.sleep(delay)
    return result


def download_sbp(session: requests.Session) -> None:
    conf = cfg()["sbp"]
    for page in conf["pages"]:
        source = f"sbp/{page['folder']}"
        try:
            resp = _get(session, page["url"])
            resp.raise_for_status()
        except requests.RequestException as exc:
            log.warning("%s: page failed (%s)", source, exc)
            _record(source, status="failed", url=page["url"], error=str(exc)[:200])
            continue
        urls = discover_links(resp.text, page["extensions"])
        result = _download_files(session, urls, data_path("external") / "sbp" / page["folder"], conf["delay_seconds"],
                                 immutable=page.get("immutable", False))
        log.info("%s: %d links, %d saved, %d kept, %d failed", source, len(urls), result["saved"], result["kept"], len(result["failed"]))
        _record(source, status="ok" if not result["failed"] else "partial", url=page["url"], links=len(urls), **result)


MONTHS = ["january", "february", "march", "april", "may", "june", "july", "august", "september", "october", "november", "december"]


def bulletin_issues(page_html: str, months: list[str], start_year: int) -> list[str]:
    """Links to the chosen monthly issues from start_year on, plus the newest issue of all."""
    found = {}
    for url, month, year in re.findall(r'href=["\'](https?://[^"\']*statistical-bulletin-(\w+?)-(\d{4}))["\']', page_html, flags=re.I):
        if month.lower() in MONTHS:
            found[(int(year), MONTHS.index(month.lower()))] = url
    chosen = {k: u for k, u in found.items() if k[0] >= start_year and MONTHS[k[1]] in months}
    if found:
        newest = max(found)
        chosen[newest] = found[newest]
    return [chosen[k] for k in sorted(chosen)]


def download_sbp_bulletin(session: requests.Session) -> None:
    """Chapters of SBP's monthly Statistical Bulletin: the history of CPI, industry and capital markets."""
    conf = cfg()["sbp"]["bulletin"]
    resp = _get(session, conf["url"])
    resp.raise_for_status()
    issues = bulletin_issues(resp.text, conf["months"], conf["start_year"])
    wanted = re.compile("|".join(conf["chapters"]), re.I)
    folder = data_path("external") / "sbp" / "statistical_bulletin"
    totals = {"saved": 0, "kept": 0, "bytes": 0, "failed": {}}
    for issue in issues:
        try:
            page = _get(session, issue)
            page.raise_for_status()
        except requests.RequestException as exc:
            totals["failed"][issue] = type(exc).__name__
            continue
        urls = [u for u in discover_links(page.text, ["pdf"]) if wanted.search(u.rsplit("/", 1)[-1])]
        result = _download_files(session, urls, folder, conf["delay_seconds"], immutable=True)
        totals["saved"] += result["saved"]
        totals["kept"] += result["kept"]
        totals["bytes"] += result["bytes"]
        totals["failed"].update(result["failed"])
        time.sleep(conf["delay_seconds"])

    # Issues from before SBP's new site are on its archive host; not every chapter exists every time.
    archive = conf["archive"]
    missing = 0
    for year in range(archive["start_year"], archive["end_year"] + 1):
        for month in archive["months"]:
            for chapter in archive["chapters"]:
                url = archive["url"].format(year=year, month=month, chapter=chapter)
                result = _download_files(session, [url], folder, conf["delay_seconds"], immutable=True,
                                         save_as=f"archive_{chapter}_{year}-{month}.pdf")
                totals["saved"] += result["saved"]
                totals["kept"] += result["kept"]
                totals["bytes"] += result["bytes"]
                missing += len(result["failed"])
    log.info("SBP bulletin: %d issues + archive, %d saved, %d kept, %d failed, %d archive chapters absent",
             len(issues), totals["saved"], totals["kept"], len(totals["failed"]), missing)
    _record("sbp/statistical_bulletin", status="ok" if not totals["failed"] else "partial", issues=len(issues), archive_absent=missing, **totals)


def download_files(session: requests.Session) -> None:
    """Single published files: CPI, commodity prices and uncertainty / risk indexes."""
    conf = cfg()["files"]
    for item in conf:
        source = f"files/{item['name']}"
        result = _download_files(session, [item["url"]], data_path("external") / "files", 1.0, save_as=item.get("save_as"))
        log.info("%s: %s", source, "failed" if result["failed"] else "ok")
        _record(source, status="failed" if result["failed"] else "ok", url=item["url"], **result)


# ---------- World Bank ----------
def world_bank_rows(payload: list, indicator: str, name: str) -> list[dict]:
    return [{"indicator": indicator, "name": name, "year": int(r["date"]), "value": float(r["value"])}
            for r in (payload[1] if len(payload) > 1 and payload[1] else []) if r["value"] is not None]


def download_world_bank(session: requests.Session) -> None:
    conf = cfg()["world_bank"]
    rows, failed = [], {}
    for code, name in conf["indicators"].items():
        try:
            resp = _get(session, conf["url"].format(indicator=code))
            resp.raise_for_status()
            rows += world_bank_rows(resp.json(), code, name)
        except (requests.RequestException, ValueError) as exc:
            failed[code] = type(exc).__name__
        time.sleep(0.5)
    path = _save_table(rows, "world_bank", "pakistan_indicators")
    log.info("World Bank: %d values, %d failed", len(rows), len(failed))
    _record("world_bank", status="ok" if not failed else "partial", rows=len(rows), path=str(path.name), failed=failed)


# ---------- Yahoo Finance ----------
def _yf():
    try:
        import yfinance
    except ImportError as exc:
        raise SystemExit('yfinance is missing: pip install -e ".[external]"') from exc
    return yfinance


def download_world_prices(session: requests.Session) -> None:
    """Daily world markets, commodities and currencies. Yahoo's data is unofficial."""
    yf = _yf()
    conf = cfg()["yahoo"]
    frames, failed = [], {}
    for ticker, name in conf["series"].items():
        try:
            h = yf.Ticker(ticker).history(start=conf["start"], auto_adjust=False)
        except Exception as exc:  # yfinance raises many types; one series must not stop the rest
            failed[ticker] = type(exc).__name__
            continue
        if h.empty:
            failed[ticker] = "empty"
            continue
        h = h.reset_index().rename(columns=str.lower)
        h["date"] = pd.to_datetime(h["date"]).dt.tz_localize(None).dt.normalize()
        frames.append(h[["date", "open", "high", "low", "close", "volume"]].assign(ticker=ticker, name=name))
        time.sleep(conf["delay_seconds"])
    if frames:
        out = pd.concat(frames, ignore_index=True)
        _save_table(out, "world", "prices_daily")
    log.info("World prices: %d series, %d failed", len(frames), len(failed))
    _record("world_prices", status="ok" if not failed else "partial", series=len(frames), failed=failed)


def statement_rows(symbol: str, statement: str, freq: str, table: pd.DataFrame | None) -> list[dict]:
    """A yfinance statement (items as rows, periods as columns) as long rows, without blanks."""
    if table is None or table.empty:
        return []
    return [{"symbol": symbol, "statement": statement, "freq": freq, "period": pd.Timestamp(period).date().isoformat(),
             "item": str(item), "value": float(value)}
            for j, period in enumerate(table.columns)
            for item, value in table.iloc[:, j].items() if pd.notna(value)]


def universe_symbols() -> list[str]:
    """Today's rated stocks first, then every stock in the liquid universe since 2019.

    Past members are included so history is not limited to today's winners.
    """
    processed = data_path("processed")
    current = pd.read_parquet(processed / "predictions_latest.parquet", columns=["symbol"])["symbol"].tolist()
    f = pd.read_parquet(processed / "features.parquet", columns=["date", "symbol", "in_universe"])
    past = f.loc[f["in_universe"] & (f["date"] >= "2019-01-01"), "symbol"].unique().tolist()
    return list(dict.fromkeys(current + sorted(past)))


def download_yahoo_fundamentals(session: requests.Session) -> None:
    """Statements and dividends of PSX stocks. To be cross-checked with PSX before use."""
    yf = _yf()
    conf = cfg()["yahoo"]
    folder = data_path("external") / "yahoo_fundamentals"
    folder.mkdir(parents=True, exist_ok=True)
    statements = {"income": ("income_stmt", "quarterly_income_stmt"), "balance": ("balance_sheet", "quarterly_balance_sheet"),
                  "cashflow": ("cashflow", "quarterly_cashflow")}
    done = empty = 0
    failed = {}
    symbols = universe_symbols()
    for symbol in symbols:
        target = folder / f"{symbol}.parquet"
        if _is_fresh(target) or _is_fresh(folder / f"{symbol}.empty"):
            done += 1
            continue
        try:
            t = yf.Ticker(f"{symbol}.KA")
            rows = []
            for statement, (annual, quarterly) in statements.items():
                rows += statement_rows(symbol, statement, "annual", getattr(t, annual))
                rows += statement_rows(symbol, statement, "quarterly", getattr(t, quarterly))
            try:
                dividends = t.dividends
            except AttributeError:  # yfinance's reply for a symbol Yahoo has no price history for
                dividends = pd.Series(dtype=float)
            rows += [{"symbol": symbol, "statement": "dividend", "freq": "event", "period": d.date().isoformat(),
                      "item": "Dividend", "value": float(v)} for d, v in dividends.items()]
        except Exception as exc:  # one symbol must not stop the rest
            failed[symbol] = type(exc).__name__
            continue
        if rows:
            pd.DataFrame(rows).to_parquet(target, index=False)
            done += 1
        else:
            (folder / f"{symbol}.empty").touch()
            empty += 1
        time.sleep(conf["delay_seconds"])
    log.info("Yahoo fundamentals: %d with data, %d empty, %d failed of %d", done, empty, len(failed), len(symbols))
    _record("yahoo_fundamentals", status="ok" if not failed else "partial", symbols=len(symbols), with_data=done, empty=empty, failed=failed)


# ---------- weather ----------
def download_weather(session: requests.Session) -> None:
    conf = cfg()["weather"]
    frames, failed = [], {}
    for city, (lat, lon) in conf["cities"].items():
        try:
            resp = _get(session, conf["url"], params={
                "latitude": lat, "longitude": lon, "start_date": conf["start"], "end_date": date.today().isoformat(),
                "daily": ",".join(conf["variables"]), "timezone": "Asia/Karachi"}, retries=2)
            resp.raise_for_status()
            frames.append(pd.DataFrame(resp.json()["daily"]).rename(columns={"time": "date"}).assign(city=city))
        except (requests.RequestException, KeyError, ValueError) as exc:
            failed[city] = type(exc).__name__
        time.sleep(1.0)
    if frames:
        out = pd.concat(frames, ignore_index=True)
        out["date"] = pd.to_datetime(out["date"])
        _save_table(out.dropna(subset=conf["variables"], how="all"), "weather", "pakistan_cities_daily")
    log.info("Weather: %d cities, %d failed", len(frames), len(failed))
    _record("weather", status="ok" if not failed else "partial", cities=len(frames), failed=failed)


# ---------- GDELT ----------
def gdelt_rows(payload: dict, topic: str, measure: str) -> list[dict]:
    rows = []
    for series in payload.get("timeline", []):
        for p in series.get("data", []):
            rows.append({"date": f"{p['date'][:4]}-{p['date'][4:6]}-{p['date'][6:8]}", "topic": topic, "measure": measure, "value": float(p["value"])})
    return rows


def download_gdelt(session: requests.Session) -> None:
    """Daily tone and volume of world news coverage by topic. One request per chunk, paced as GDELT asks."""
    conf = cfg()["gdelt"]
    folder = data_path("external") / "gdelt" / "chunks"
    folder.mkdir(parents=True, exist_ok=True)
    failed, this_year = {}, date.today().year
    for topic, query in conf["topics"].items():
        for mode, measure in conf["modes"].items():
            for year in range(conf["start_year"], this_year + 1):
                chunk = folder / f"{topic}_{measure}_{year}.parquet"
                if chunk.exists() and year < this_year:
                    continue
                params = {"query": query, "mode": mode, "format": "json",
                          "startdatetime": f"{year}0101000000", "enddatetime": f"{year}1231235959"}
                key = f"{topic}/{measure}/{year}"
                try:
                    resp = _get(session, conf["url"], params=params, retries=4, backoff=30.0)
                    resp.raise_for_status()
                    rows = gdelt_rows(resp.json(), topic, measure)
                    pd.DataFrame(rows, columns=["date", "topic", "measure", "value"]).to_parquet(chunk, index=False)
                except (requests.RequestException, ValueError) as exc:
                    failed[key] = type(exc).__name__
                time.sleep(conf["delay_seconds"])
    chunks = [pd.read_parquet(p) for p in folder.glob("*.parquet")]
    rows = 0
    if chunks:
        out = pd.concat([c for c in chunks if len(c)], ignore_index=True)
        out["date"] = pd.to_datetime(out["date"])
        rows = len(out)
        _save_table(out.sort_values(["topic", "measure", "date"]), "gdelt", "tone_volume_daily")
    log.info("GDELT: %d daily values, %d chunks failed", rows, len(failed))
    _record("gdelt", status="ok" if not failed else "partial", rows=rows, failed=failed)


# ---------- Wayback Machine: old PSX company pages ----------
def quarterly_snapshots(stamps: list[str]) -> list[str]:
    """The last snapshot of each calendar quarter: enough to see every result as it was published."""
    best: dict[tuple[str, int], str] = {}
    for s in sorted(stamps):
        best[(s[:4], (int(s[4:6]) - 1) // 3)] = s
    return sorted(best.values())


def download_wayback(session: requests.Session) -> None:
    conf = cfg()["wayback"]
    root = data_path("raw") / "psx" / "company_snapshots"
    symbols = universe_symbols()
    saved = kept = 0
    no_copies, failed = [], {}
    for n, symbol in enumerate(symbols, 1):
        folder = root / symbol
        index = folder / "snapshots.json"
        try:
            if index.exists():
                stamps = json.loads(index.read_text(encoding="utf-8"))
            else:
                resp = _get(session, conf["cdx_url"], params={
                    "url": conf["page"].format(symbol=symbol), "output": "json", "fl": "timestamp",
                    "filter": "statuscode:200", "collapse": "timestamp:6"}, timeout=120, backoff=45.0)
                resp.raise_for_status()
                rows = resp.json() if resp.text.strip() else []
                stamps = quarterly_snapshots([r[0] for r in rows[1:]])
                folder.mkdir(parents=True, exist_ok=True)
                index.write_text(json.dumps(stamps), encoding="utf-8")
                time.sleep(conf["delay_seconds"])
        except (requests.RequestException, ValueError) as exc:
            failed[symbol] = type(exc).__name__
            continue
        if not stamps:
            no_copies.append(symbol)
        for ts in stamps:
            target = folder / f"{ts[:8]}.html.gz"
            if target.exists():
                kept += 1
                continue
            url = conf["snapshot"].format(timestamp=ts, page=conf["page"].format(symbol=symbol))
            try:
                resp = _get(session, url, timeout=120, backoff=45.0)
            except requests.RequestException as exc:
                failed[f"{symbol}/{ts[:8]}"] = type(exc).__name__
                continue
            if resp.status_code == 200 and b"company__" in resp.content:
                target.write_bytes(gzip.compress(resp.content))
                saved += 1
            else:
                failed[f"{symbol}/{ts[:8]}"] = resp.status_code
            time.sleep(conf["delay_seconds"])
        if n % 10 == 0:
            log.info("Wayback: %d/%d symbols, %d pages saved, %d kept, %d failed", n, len(symbols), saved, kept, len(failed))
            _record("wayback", status="running", symbols_done=n, symbols=len(symbols), saved=saved, kept=kept, no_copies=no_copies, failed=len(failed))
    log.info("Wayback: done, %d pages saved, %d kept, %d failed", saved, kept, len(failed))
    _record("wayback", status="ok" if not failed else "partial", symbols=len(symbols), saved=saved, kept=kept, no_copies=no_copies, failed=failed)


SOURCES: dict[str, Callable[[requests.Session], None]] = {
    "sbp": download_sbp,
    "sbp_bulletin": download_sbp_bulletin,
    "files": download_files,
    "world_bank": download_world_bank,
    "world_prices": download_world_prices,
    "weather": download_weather,
    "gdelt": download_gdelt,
    "yahoo_fundamentals": download_yahoo_fundamentals,
    "wayback": download_wayback,
}
SLOW = {"wayback"}


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Download free fundamental, economic and world data into data/external")
    parser.add_argument("--all", action="store_true", help="include the slow sources (Wayback takes hours)")
    parser.add_argument("--only", nargs="+", choices=list(SOURCES), help="run only these sources")
    args = parser.parse_args(argv)
    names = args.only or [n for n in SOURCES if args.all or n not in SLOW]
    session = _session()
    for name in names:
        t0 = time.perf_counter()
        log.info("== %s ==", name)
        try:
            SOURCES[name](session)
        except Exception as exc:  # one source being down must not stop the others
            log.exception("%s failed", name)
            _record(name, status="failed", error=f"{type(exc).__name__}: {exc}"[:300])
        log.info("== %s done in %.0fs ==", name, time.perf_counter() - t0)


if __name__ == "__main__":
    main()
