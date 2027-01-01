"""Match news articles to the PSX companies they are about.

An article belongs to a company when its headline or summary names it:

- by a name of at least two capitalised words, as news writes it ("Lucky Cement", "Oil and
  Gas Development"), taken from the PSX market name and from the first words of the PSX
  profile ("Lucky Cement Limited was incorporated ..."); a name two companies share is
  dropped, and a name made only of common words ("Pakistan Limited") is never used;
- by an acronym the profile gives in brackets ("... Company Limited (OGDCL)");
- by ticker (the `symbols` tag of psx_ai.news.feeds), with two checks, because news often
  uses the same letters for something else: "non-performing loan (NPL)", "Spud Energy Ltd
  (SEL)", "BOK raises base rate" (Bank of Korea). A ticker in brackets counts only when the
  words before the bracket are one of the company's names, and a ticker outside brackets
  does not count in a story about world markets.
"""

from __future__ import annotations

import re
from collections import defaultdict

import pandas as pd

# Words that cannot make a name distinctive on their own.
COMMON_WORDS = {
    "pakistan", "pak", "the", "of", "and", "company", "limited", "ltd", "industries", "international",
    "group", "holdings", "corporation", "mills", "bank", "textile", "textiles", "energy", "power",
    "fund", "modaraba",
}
# Names that stand for something else in the news: market reports call the exchange itself
# "Pakistan Stock Exchange", which is not news about the listed company PSX.
NOT_COMPANY_NAMES = {"Pakistan Stock Exchange", "Pak Stock Exchange"}
# Capitalised words that may follow a name without making it a longer, different name.
NAME_FOLLOWERS = {"Ltd", "Limited", "Company", "Co", "Corporation", "Corp", "PLC", "Plc", "Pakistan"}
# A ticker written outside brackets counts only in a story set in Pakistan.
PAKISTAN_CONTEXT = re.compile(r"\b(Pakistan\w*|PSX|KSE|Karachi|Lahore|Islamabad|Punjab|Sindh|Khyber|Balochistan|"
                              r"SECP|SBP|Rs\s?\d)", re.IGNORECASE)
SUFFIX = re.compile(r"[\s,.]*\b(?:Limited|Ltd|Company|Co|Corporation|Corp|\(?Pvt\)?)\.?\s*$", re.IGNORECASE)
LEAD_NAME = re.compile(r"^\s*(?:The\s+)?(.{3,90}?)\s+(?:Limited|Ltd)\b\.?(?:\s*\(([A-Z][A-Z0-9]{2,7})\))?")
JOINERS = {"of", "and", "&", "(Pvt.)", "(Pvt)"}


def normalize(text: str) -> str:
    """Spelling that differs between PSX names and news: '&' vs 'and', British -ise."""
    text = re.sub(r"\s*&\s*", " and ", text or "")
    text = re.sub(r"Fertiliser", "Fertilizer", text)
    return re.sub(r"\s+", " ", text).strip()


def clean_name(name: str) -> str:
    name = normalize(name)
    while True:
        stripped = SUFFIX.sub("", name).strip()
        if stripped == name:
            return name
        name = stripped


def is_usable(name: str) -> bool:
    """At least two words, all capitalised (joiners aside), one of them not a common word."""
    words = name.split()
    if len(words) < 2:
        return False
    if not all(w in JOINERS or w[0].isupper() or w[0].isdigit() for w in words):
        return False
    return any(w.lower().strip(".,()") not in COMMON_WORDS for w in words if w not in JOINERS)


def company_names(market_name: str | None, description: str | None) -> tuple[set[str], set[str]]:
    """(names, acronyms) of one company."""
    names, acronyms = set(), set()
    if market_name:
        names.add(clean_name(market_name))
    m = LEAD_NAME.match(normalize((description or "")[:200]))
    if m:
        names.add(clean_name(m.group(1)))
        if m.group(2):
            acronyms.add(m.group(2))
    return {n for n in names if is_usable(n) and n not in NOT_COMPANY_NAMES}, acronyms


def build_aliases(companies: dict[str, tuple[str | None, str | None]]) -> tuple[dict[str, set[str]], dict[str, str]]:
    """Per symbol its usable names; and acronym -> symbol. Names or acronyms that two
    companies share are dropped."""
    owners: dict[str, set[str]] = defaultdict(set)
    acro_owners: dict[str, set[str]] = defaultdict(set)
    for sym, (market_name, description) in companies.items():
        names, acronyms = company_names(market_name, description)
        for n in names:
            owners[n].add(sym)
        for a in acronyms - {sym}:
            acro_owners[a].add(sym)
    aliases: dict[str, set[str]] = defaultdict(set)
    for name, syms in owners.items():
        if len(syms) == 1:
            aliases[next(iter(syms))].add(name)
    acronyms = {a: next(iter(s)) for a, s in acro_owners.items() if len(s) == 1 and a not in companies}
    return dict(aliases), acronyms


def _bracket_name(text: str, start: int) -> str:
    """The capitalised words just before a '(' at `start` ('' when they are lower case)."""
    words = re.findall(r"[\w.'&-]+", text[max(0, start - 80):start])
    taken = []
    for w in reversed(words):
        if w[0].isupper() or w[0].isdigit() or w in {"of", "and"}:
            taken.append(w)
        else:
            break
    return clean_name(" ".join(reversed(taken)))


def part_of_longer_name(text: str, start: int, end: int) -> bool:
    """True when the matched name sits inside a longer proper name: "Swiss National Bank",
    "Habib Bank AG Zurich". A name at the start of a sentence, after "The" or after a
    hyphenated word ("PSX-listed Apna Microfinance Bank") is fine."""
    before = re.search(r"([\w.'-]+)\s$", text[max(0, start - 40):start])
    if before:
        word = before.group(1)
        if word[0].isupper() and "-" not in word and not word.endswith("'s") and word not in {"The", "THE"}:
            return True
    after = re.match(r"\s([\w.'-]+)", text[end:end + 40])
    return bool(after and after.group(1)[0].isupper() and after.group(1).rstrip(".,") not in NAME_FOLLOWERS)


def ticker_counts(text: str, ticker: str, names: set[str]) -> bool:
    """Does this mention of `ticker` refer to the PSX company?"""
    in_brackets = list(re.finditer(rf"\(\s*{re.escape(ticker)}\s*\)", text))
    for m in in_brackets:
        before = _bracket_name(text, m.start())
        if before and any(n in before or before in n for n in names):
            return True
    if in_brackets:
        return False  # the brackets explain the letters as some other name
    if not PAKISTAN_CONTEXT.search(text):
        return False  # "BOK raises base rate" (Bank of Korea), "APL Apollo" (India)
    return re.search(rf"(?<![\w]){re.escape(ticker)}(?![\w])", text) is not None


def match_company_news(news: pd.DataFrame, companies: dict[str, tuple[str | None, str | None]]) -> dict[str, list[dict]]:
    """symbol -> articles naming that company, newest first."""
    if news is None or not len(news):
        return {}
    aliases, acronyms = build_aliases(companies)
    by_name = {n: s for s, ns in aliases.items() for n in ns}
    pattern = None
    if by_name or acronyms:
        terms = sorted([*by_name, *acronyms], key=len, reverse=True)
        pattern = re.compile(r"(?<![\w])(" + "|".join(map(re.escape, terms)) + r")(?![\w])")

    out: dict[str, list[dict]] = defaultdict(list)
    for row in news.sort_values("published", ascending=False).itertuples(index=False):
        text = normalize(f"{row.title} | {row.summary or ''}")
        found = set()
        if pattern is not None:
            for m in pattern.finditer(text):
                term = m.group(1)
                if term in by_name and part_of_longer_name(text, m.start(), m.end()):
                    continue
                found.add(by_name.get(term) or acronyms[term])
        for sym in (list(row.symbols) if row.symbols is not None else []):
            if sym in companies and sym not in found and ticker_counts(text, sym, aliases.get(sym, set())):
                found.add(sym)
        for sym in found:
            out[sym].append({
                "published": pd.Timestamp(row.published),
                "source": row.source,
                "title": row.title,
                "link": row.link,
                "sentiment": row.sentiment,
            })
    return dict(out)


def names_for_matching(snapshot: pd.DataFrame, companies: dict[str, dict]) -> dict[str, tuple[str | None, str | None]]:
    """symbol -> (PSX market name, PSX profile description) for every known company."""
    names = dict(zip(snapshot["symbol"], snapshot["company_name"])) if len(snapshot) else {}
    out = {s: (names.get(s), (c.get("profile") or {}).get("description")) for s, c in companies.items()}
    for s, n in names.items():
        out.setdefault(s, (n, None))
    return out
