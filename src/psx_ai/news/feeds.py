"""Business news from free RSS feeds (Dawn, Business Recorder), tagged for the dashboard.

Each run fetches the feeds, merges them into data/processed/news.parquet (deduplicated, last
NEWS_DAYS days kept) and tags every article with:
- category: PSX, Corporate, Sectors, Economy or Global (keyword rules),
- symbols: PSX tickers written in the headline or summary,
- sector: the first sector named,
- sentiment: Positive / Negative / Neutral from a small finance word list. This is a simple
  lexicon score, not a trained NLP model (that is Phase 5); the dashboard says so.

Only the headline, a short summary and the link are stored; the article stays on the
publisher's site.
"""

from __future__ import annotations

import argparse
import html
import re
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime

import pandas as pd
import requests

from psx_ai.config import data_path, load_config
from psx_ai.logging_utils import get_logger

log = get_logger("psx_ai.news")

NEWS_DAYS = 120
SUMMARY_CHARS = 320
MEDIA = "{http://search.yahoo.com/mrss/}content"
COLUMNS = ["id", "published", "source", "title", "summary", "link", "image", "category", "tags",
           "symbols", "sector", "sentiment", "sentiment_score"]

CATEGORY_RULES = [
    ("PSX", r"\b(psx|kse[- ]?100|kse[- ]?30|kmi[- ]?30|pakistan stock exchange|local bourse|bourse|benchmark index)\b"),
    ("Corporate", r"\b(profit|earnings|dividend|payout|board of directors|net income|revenue|merger|acquisition|ipo|listing|ltd|limited)\b"),
    ("Economy", r"\b(sbp|state bank|central bank|policy rate|interest rate|inflation|cpi|imf|budget|gdp|rupee|forex|reserves|tax\w*|exports?|imports?|remittances?|petrol|diesel|circular debt|current account|wheat)\b"),
    ("Sectors", r"\b(cement|banks?|banking|fertili[sz]ers?|urea|oil|gas|lng|refiner(y|ies)|textiles?|power|ipps?|auto(mobile)?s?|cars?|pharma\w*|drugs?|medicines?|steel|telecom|technology)\b"),
    ("Global", r"\b(global|world|us|u\.s\.|china|gulf|saudi|uae|fed|wall street|asia\w*|europe\w*|brent|crude|gold|sri lank\w*|india\w*|iran|egypt|bourses|shares|stocks)\b"),
]

SECTOR_WORDS = {
    "cement": "Cement", "bank": "Commercial Banks", "banks": "Commercial Banks", "banking": "Commercial Banks",
    "fertiliser": "Fertilizer", "fertilizer": "Fertilizer", "urea": "Fertilizer",
    "refinery": "Refinery", "refineries": "Refinery", "textile": "Textile Composite", "textiles": "Textile Composite",
    "power": "Power Generation & Distribution", "ipp": "Power Generation & Distribution", "ipps": "Power Generation & Distribution",
    "auto": "Automobile Assembler", "autos": "Automobile Assembler", "car": "Automobile Assembler", "cars": "Automobile Assembler",
    "pharma": "Pharmaceuticals", "pharmaceutical": "Pharmaceuticals", "drug": "Pharmaceuticals",
    "telecom": "Technology & Communication", "technology": "Technology & Communication",
    "oil": "Oil & Gas Exploration Companies", "gas": "Oil & Gas Exploration Companies", "steel": "Engineering",
}

POSITIVE = {
    "gain", "gains", "gained", "rise", "rises", "rose", "surge", "surges", "surged", "rally", "rallies", "rallied",
    "jump", "jumps", "jumped", "climb", "climbs", "record", "higher", "growth", "grows", "grew", "boost",
    "boosts", "improve", "improves", "improved", "recovery", "recovers", "bullish", "upgrade", "upgrades",
    "profit", "profits", "inflows", "beats", "strong", "stronger", "approves", "approved", "surplus", "positive",
    "optimism", "expands", "expansion", "eases", "relief", "rebound", "rebounds",
}
NEGATIVE = {
    "fall", "falls", "fell", "drop", "drops", "dropped", "decline", "declines", "declined", "slump", "slumps",
    "plunge", "plunges", "plunged", "loss", "losses", "bearish", "downgrade", "downgrades", "deficit", "crisis",
    "default", "outflows", "concern", "concerns", "weak", "weaker", "slows", "slowdown", "cuts", "lower",
    "pressure", "selling", "sell-off", "negative", "fears", "risks", "shortage", "hike", "hikes",
}
# Words that look like tickers but are ordinary words or abbreviations in news text.
NOT_TICKERS = {"PSX", "KSE", "SBP", "IMF", "GDP", "CPI", "US", "UK", "UAE", "PM", "CEO", "IPO", "LNG", "OGRA",
               "NEPRA", "FBR", "ECC", "PKR", "USD", "AI", "IT", "POWER", "BATA", "THE", "PTI", "PPP", "PMLN"}


def clean_html(text: str | None) -> str:
    """Plain text from feed HTML. Some articles embed charts whose <style>/<script> code would
    otherwise leak into the summary, so those blocks and any leftover CSS are dropped."""
    text = html.unescape(text or "")
    text = re.sub(r"<(style|script)[^>]*>.*?</\1>", " ", text, flags=re.S | re.I)
    text = re.sub(r"<[^>]+>", " ", text)
    text = re.sub(r"@import\s+url\([^)]*\)\s*;?", " ", text)
    text = re.sub(r"[.#]?[^.!?{}]*\{[^{}]*\}", " ", text)  # CSS rules: ".selector { ... }"
    return re.sub(r"\s+", " ", text).strip()


def _summary(text: str) -> str:
    if len(text) <= SUMMARY_CHARS:
        return text
    cut = text[:SUMMARY_CHARS].rsplit(" ", 1)[0]
    return cut.rstrip(",.;:") + "..."


def parse_feed(xml: bytes | str, source: str) -> list[dict]:
    """RSS 2.0 items -> plain dicts (untagged)."""
    root = ET.fromstring(xml)
    items = []
    for it in root.iter("item"):
        link = (it.findtext("link") or "").strip()
        title = clean_html(it.findtext("title"))
        if not link or not title:
            continue
        try:
            published = parsedate_to_datetime(it.findtext("pubDate") or "").astimezone(timezone.utc)
        except (TypeError, ValueError):
            published = datetime.now(timezone.utc)
        media = it.find(MEDIA)
        enclosure = it.find("enclosure")
        image = (media.get("url") if media is not None else None) or (enclosure.get("url") if enclosure is not None else None)
        items.append({
            "id": (it.findtext("guid") or link).strip(),
            "published": published,
            "source": source,
            "title": title,
            "summary": _summary(clean_html(it.findtext("description"))),
            "link": link,
            "image": image,
        })
    return items


def tag(item: dict, tickers: set[str]) -> dict:
    """Category, tags, tickers, sector and lexicon sentiment of one article."""
    text = f"{item['title']} {item['summary']}"
    low = text.lower()
    # The headline decides the category; the summary only adds tags (it often mentions side topics).
    head = item["title"].lower()
    in_title = [name for name, pattern in CATEGORY_RULES if re.search(pattern, head)]
    tags = in_title + [name for name, pattern in CATEGORY_RULES if name not in in_title and re.search(pattern, low)]
    symbols = sorted({t for t in re.findall(r"\b[A-Z][A-Z0-9]{2,7}\b", text) if t in tickers and t not in NOT_TICKERS})
    if symbols and "Corporate" not in tags:
        tags.insert(1 if tags[:1] == ["PSX"] else 0, "Corporate")
    # Sector from the headline; from the summary only for market / company / sector stories.
    words = re.findall(r"[a-z]+", head) + (re.findall(r"[a-z]+", low) if tags[:1] and tags[0] in ("PSX", "Corporate", "Sectors") else [])
    sector = next((SECTOR_WORDS[w] for w in words if w in SECTOR_WORDS), None)

    def score(s: str) -> int:
        words = re.findall(r"[a-z-]+", s.lower())
        return sum(w in POSITIVE for w in words) - sum(w in NEGATIVE for w in words)

    sentiment_score = 2 * score(item["title"]) + score(item["summary"])
    return {
        **item,
        "category": tags[0] if tags else "Economy",
        "tags": tags or ["Economy"],
        "symbols": symbols,
        "sector": sector,
        "sentiment": "Positive" if sentiment_score > 0 else "Negative" if sentiment_score < 0 else "Neutral",
        "sentiment_score": sentiment_score,
    }


def news_path():
    return data_path("processed") / "news.parquet"


def _tickers() -> set[str]:
    path = data_path("processed") / "symbols.parquet"
    if not path.exists():
        return set()
    sym = pd.read_parquet(path, columns=["symbol", "is_active"])
    return set(sym.loc[sym["is_active"], "symbol"])


def update_news(session: requests.Session | None = None) -> pd.DataFrame:
    cfg = load_config("data")
    feeds = cfg.get("news", {}).get("feeds", [])
    session = session or requests.Session()
    session.headers["User-Agent"] = cfg["psx"]["user_agent"]
    tickers = _tickers()

    fresh = []
    for feed in feeds:
        try:
            resp = session.get(feed["url"], timeout=cfg["psx"]["timeout_seconds"])
            resp.raise_for_status()
            items = parse_feed(resp.content, feed["name"])
            fresh += [tag(i, tickers) for i in items]
            log.info("%s: %d articles", feed["name"], len(items))
        except Exception as exc:  # one feed being down must not stop the others
            log.warning("Feed %s failed: %s", feed["name"], exc)

    path = news_path()
    old = pd.read_parquet(path) if path.exists() else pd.DataFrame(columns=COLUMNS)
    new = pd.DataFrame(fresh, columns=COLUMNS)
    merged = pd.concat([new, old], ignore_index=True) if len(old) else new
    merged["published"] = pd.to_datetime(merged["published"], utc=True)
    cutoff = pd.Timestamp.now(tz="UTC") - timedelta(days=NEWS_DAYS)
    merged = (merged.drop_duplicates("id", keep="first")
              .loc[lambda d: d["published"] >= cutoff]
              .sort_values("published", ascending=False)
              .reset_index(drop=True))
    path.parent.mkdir(parents=True, exist_ok=True)
    merged.to_parquet(path, index=False)
    log.info("News: %d articles stored", len(merged))
    return merged


def main(argv: list[str] | None = None) -> None:
    argparse.ArgumentParser(description="Fetch business news (RSS) into data/processed/news.parquet").parse_args(argv)
    update_news()


if __name__ == "__main__":
    main()
