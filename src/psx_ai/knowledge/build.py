"""Build the company knowledge base.

1. Download each active company's PSX page (polite, resumable; raw HTML kept per date):
       data/raw/psx/company_pages/<SYMBOL>/<YYYY-MM-DD>.html
2. Parse it:
       data/processed/knowledge/companies/<SYMBOL>.json
3. Write one Markdown knowledge card per company, combining the PSX profile with our own
   market data, dividend history, AI signals and recent news naming the company (what the
   chat bot will retrieve):
       data/processed/knowledge/cards/<SYMBOL>.md
       data/processed/knowledge/index.json

Usage::

    psx-build-knowledge                  # download stale pages, parse, write cards (~15 min first time)
    psx-build-knowledge --cards-only     # refresh cards from saved pages + latest market data
    psx-build-knowledge --symbols OGDC HBL
"""

from __future__ import annotations

import argparse
import json
import time
from datetime import date, datetime, timedelta
from pathlib import Path

import pandas as pd
import requests

from psx_ai.config import data_path, load_config
from psx_ai.knowledge.cards import NEWS_DAYS, render_card
from psx_ai.knowledge.psx_company import parse_company_page
from psx_ai.logging_utils import get_logger
from psx_ai.news.companies import match_company_news, names_for_matching

log = get_logger(__name__)


def raw_dir() -> Path:
    return data_path("raw") / "psx" / "company_pages"


def knowledge_dir() -> Path:
    path = data_path("processed") / "knowledge"
    (path / "companies").mkdir(parents=True, exist_ok=True)
    (path / "cards").mkdir(parents=True, exist_ok=True)
    return path


def latest_page(symbol: str) -> Path | None:
    pages = sorted((raw_dir() / symbol).glob("*.html"))
    return pages[-1] if pages else None


def download_pages(symbols: list[str], max_age_days: int) -> dict[str, int]:
    cfg = load_config("data")["psx"]
    session = requests.Session()
    session.headers["User-Agent"] = cfg["user_agent"]
    cutoff = date.today() - timedelta(days=max_age_days)
    stats = {"downloaded": 0, "fresh": 0, "failed": 0}

    for i, sym in enumerate(symbols, 1):
        page = latest_page(sym)
        if page and date.fromisoformat(page.stem) > cutoff:
            stats["fresh"] += 1
            continue
        url = cfg["company_url"].format(symbol=sym)
        try:
            resp = session.get(url, timeout=cfg["timeout_seconds"])
            resp.raise_for_status()
            if 'class="company__profile"' not in resp.text:
                raise ValueError("no company profile on page")
            target = raw_dir() / sym / f"{date.today():%Y-%m-%d}.html"
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(resp.text, encoding="utf-8")
            stats["downloaded"] += 1
        except (requests.RequestException, ValueError) as exc:
            stats["failed"] += 1
            log.warning("%s: %s", sym, exc)
        if i % 50 == 0:
            log.info("%d/%d companies checked %s", i, len(symbols), stats)
        time.sleep(cfg["company_delay_seconds"])
    log.info("Download done: %s", stats)
    return stats


def parse_pages(symbols: list[str]) -> dict[str, dict]:
    cfg = load_config("data")["psx"]
    out, kdir = {}, knowledge_dir()
    for sym in symbols:
        page = latest_page(sym)
        if page is None:
            continue
        try:
            data = parse_company_page(page.read_text(encoding="utf-8"))
        except Exception as exc:  # one odd page must not stop the rest
            log.warning("%s: could not parse %s: %s", sym, page.name, exc)
            continue
        data.update({"symbol": sym, "fetched_on": page.stem, "source_url": cfg["company_url"].format(symbol=sym)})
        (kdir / "companies" / f"{sym}.json").write_text(json.dumps(data, indent=1), encoding="utf-8")
        out[sym] = data
    log.info("Parsed %d company pages", len(out))
    return out


def write_cards(symbols: list[str]) -> int:
    """Knowledge cards from parsed pages + the latest market data and signals."""
    from psx_ai.api.store import DataStore  # reuses the dashboard's snapshot logic

    store = DataStore()
    snapshot = store.snapshot.set_index("symbol")
    preds = store.predictions.set_index("symbol")
    actions = pd.read_parquet(data_path("processed") / "corporate_actions.parquet")
    as_of = store.eod["date"].max().date()
    kdir = knowledge_dir()

    companies = {}
    for sym in symbols:
        company_file = kdir / "companies" / f"{sym}.json"
        if company_file.exists():
            companies[sym] = json.loads(company_file.read_text(encoding="utf-8"))
    news = store.news
    by_company = match_company_news(news, names_for_matching(store.snapshot, companies))
    end = pd.Timestamp(as_of, tz="UTC") + pd.Timedelta(days=1)
    news_since = end - pd.Timedelta(days=NEWS_DAYS + 1)
    has_news = len(news) > 0

    index = []
    for sym in symbols:
        company = companies.get(sym)
        if sym not in snapshot.index and company is None:
            continue
        own = [a for a in by_company.get(sym, []) if news_since <= a["published"] < end]
        card = render_card(
            symbol=sym,
            as_of=as_of,
            company=company,
            market=snapshot.loc[sym] if sym in snapshot.index else None,
            prediction=preds.loc[sym] if sym in preds.index else None,
            actions=actions[actions["symbol"] == sym],
            news=own if has_news else None,
        )
        (kdir / "cards" / f"{sym}.md").write_text(card, encoding="utf-8")
        row = snapshot.loc[sym] if sym in snapshot.index else None
        index.append({
            "symbol": sym,
            "company_name": None if row is None else row["company_name"],
            "sector": None if row is None else row["sector"],
            "has_profile": company is not None,
            "profile_fetched_on": None if company is None else company["fetched_on"],
        })
    (kdir / "index.json").write_text(json.dumps(
        {"as_of": str(as_of), "generated_at": datetime.now().isoformat(timespec="seconds"), "companies": index},
        indent=1), encoding="utf-8")
    log.info("Wrote %d knowledge cards (%d with PSX profile)", len(index), sum(c["has_profile"] for c in index))
    return len(index)


def active_symbols() -> list[str]:
    symbols = pd.read_parquet(data_path("processed") / "symbols.parquet")
    return sorted(symbols.loc[symbols["is_active"], "symbol"])


def main() -> None:
    cfg = load_config("data")["psx"]
    parser = argparse.ArgumentParser(description="Build the company knowledge base")
    parser.add_argument("--symbols", nargs="*", help="default: all active symbols")
    parser.add_argument("--cards-only", action="store_true", help="skip downloading and parsing")
    parser.add_argument("--max-age-days", type=int, default=cfg["company_max_age_days"])
    args = parser.parse_args()

    symbols = [s.upper() for s in args.symbols] if args.symbols else active_symbols()
    if not args.cards_only:
        download_pages(symbols, args.max_age_days)
        parse_pages(symbols)
    write_cards(symbols)


if __name__ == "__main__":
    main()
