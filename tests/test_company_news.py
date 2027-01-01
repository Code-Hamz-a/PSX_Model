from datetime import date

import pandas as pd

from psx_ai.knowledge.cards import render_card
from psx_ai.news.companies import build_aliases, company_names, match_company_news

COMPANIES = {
    "UBL": ("United Bank", "United Bank Limited was incorporated in Pakistan ..."),
    "NBP": ("National Bank", None),
    "OGDC": ("Oil & Gas Dev", "Oil and Gas Development Company Limited (OGDCL) was incorporated ..."),
    "NPL": ("Nishat Power", "Nishat Power Limited was incorporated ..."),
    "BOK": ("Bank Of Khyber", None),
    "PSX": ("Pak Stock Exchange", "Pakistan Stock Exchange Limited was incorporated ..."),
    "SYS": ("Systems Limited", "Systems Limited was incorporated ..."),
    "FFC": ("Fauji Fert", "Fauji Fertilizer Company Limited was incorporated ..."),
}


NO_ACTIONS = pd.DataFrame({"date": pd.to_datetime([]), **{c: [] for c in ("prev_close", "ldcp", "adj_ratio", "adj_event", "ex_dividend", "ex_bonus", "ex_right")}})


def article(title, summary="", symbols=(), category="Corporate", sector=None, days_ago=1, link=None):
    return {
        "published": pd.Timestamp("2026-12-29", tz="UTC") - pd.Timedelta(days=days_ago),
        "source": "Dawn", "title": title, "summary": summary, "link": link or f"https://x/{title[:12]}",
        "category": category, "tags": [category], "symbols": list(symbols), "sector": sector,
        "sentiment": "Neutral",
    }


def matched(*articles):
    return {s: [a["title"] for a in arts] for s, arts in match_company_news(pd.DataFrame(articles), COMPANIES).items()}


def test_names_from_market_name_and_profile():
    names, acronyms = company_names("Oil & Gas Dev", "Oil and Gas Development Company Limited (OGDCL) was ...")
    assert names == {"Oil and Gas Dev", "Oil and Gas Development"}
    assert acronyms == {"OGDCL"}
    # A single word, or only common words, is never a name.
    assert company_names("Systems Limited", "Systems Limited was incorporated")[0] == set()
    # The exchange's own name stands for the market in news, not for the listed company.
    assert company_names("Pak Stock Exchange", "Pakistan Stock Exchange Limited was ...")[0] == set()


def test_shared_names_are_dropped():
    aliases, _ = build_aliases({"A": ("Habib Bank", None), "B": ("Habib Bank", None), "C": ("Lucky Cement", None)})
    assert "A" not in aliases and "B" not in aliases
    assert aliases["C"] == {"Lucky Cement"}


def test_match_by_name_and_acronym():
    out = matched(
        article("Khushhali becomes subsidiary", "KARACHI: United Bank Ltd said on Monday ..."),
        article("OGDCL makes a gas discovery in Punjab"),
        article("Fauji Fertiliser profit rises"),
    )
    assert out == {"UBL": ["Khushhali becomes subsidiary"], "OGDC": ["OGDCL makes a gas discovery in Punjab"],
                   "FFC": ["Fauji Fertiliser profit rises"]}


def test_name_inside_a_longer_name_does_not_count():
    assert matched(article("SNB watches inflation", "The Swiss National Bank said ...", category="Global")) == {}
    assert "NBP" in matched(article("The National Bank of Pakistan raises capital"))


def test_ticker_checks():
    out = matched(
        # Brackets give the letters another meaning.
        article("Bad loans fall", "Pakistan's non-performing loan (NPL) stock declined ...", symbols=["NPL"]),
        # No Pakistan context: Bank of Korea, not Bank of Khyber.
        article("BOK raises base rate by 25 bps", "SEOUL: South Korea's central bank ...", symbols=["BOK"]),
        # Plain ticker in a Pakistani story counts.
        article("UBL buys out a microfinance bank", "KARACHI: the bank said ...", symbols=["UBL"]),
        # Brackets after the company's own name count.
        article("Profit up", "ISLAMABAD: Nishat Power Ltd (NPL) posted ...", symbols=["NPL"]),
    )
    assert out == {"UBL": ["UBL buys out a microfinance bank"], "NPL": ["Profit up"]}


def test_market_reports_are_not_news_about_psx_the_company():
    assert matched(article("PSX closes higher", "The Pakistan Stock Exchange (PSX) gained ...", category="PSX")) == {}


def test_card_news_sections():
    news = [article("UBL buys out a microfinance bank", symbols=["UBL"])]
    news[0]["published"] = pd.Timestamp("2026-12-28", tz="UTC")
    market = pd.Series({"company_name": "United Bank", "sector": "Commercial Banks", "close": 380.0, "change_pct": 0.01})
    card = render_card("UBL", date(2026, 12, 29), None, market, None, NO_ACTIONS, news=news)
    assert "## Recent news about the company (last 60 days)" in card
    assert "- 2026-12-28 (Dawn, sentiment Neutral): UBL buys out a microfinance bank (https://x/UBL buys out)" in card
    assert "word-list score" in card

    empty = render_card("UBL", date(2026, 12, 29), None, market, None, NO_ACTIONS, news=[])
    assert "- No article in the last 60 days names this company." in empty
    # Without news data (pipeline not run) the section is left out.
    assert "Recent news" not in render_card("UBL", date(2026, 12, 29), None, market, None, NO_ACTIONS)
