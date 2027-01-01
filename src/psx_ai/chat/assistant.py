"""Chat answers built directly from our own data (no external API).

Common questions (top picks, stocks to avoid, market today, movers, sectors, a company) are
answered from the pipeline outputs with exact numbers and a table. Anything else goes to the
local LLM (Ollama) with the company knowledge cards, when it is running.

Replies follow the question's language: Roman Urdu or English.
"""

from __future__ import annotations

import re
from typing import Any

import pandas as pd

from psx_ai.api import stock_profile as sp
from psx_ai.chat import llm, retrieval
from psx_ai.data.indices import MAIN_INDICES
from psx_ai.knowledge.cards import NEWS_DAYS

NEWS_ITEMS = 3  # newest articles naming a company, shown under a one-company answer

# Preferred local models, best first (see reports/llm_benchmark.md).
LLM_MODELS = ["qwen2.5:7b", "gemma3:4b", "qwen2.5:3b"]

HORIZON_NAMES = {
    1: ("next session", "agle session"),
    5: ("next 5 sessions (1 week)", "agle 5 sessions (1 hafta)"),
    20: ("next 20 sessions (1 month)", "agle 20 sessions (1 mahina)"),
    63: ("next 3 months", "agle 3 mahine"),
    126: ("next 6 months", "agle 6 mahine"),
    252: ("next 12 months", "agle 12 mahine"),
}

URDU_WORDS = {
    "kya", "hai", "hain", "ka", "ki", "ke", "ko", "mujhe", "mujhy", "mujy", "kon", "kaun", "konsa", "konsay",
    "kaunsa", "batao", "bataen", "bataye", "lun", "lu", "lena", "chahiye", "cheya", "chaiye", "kaisa", "kaise",
    "kasay", "aaj", "kal", "mein", "mai", "raha", "rahi", "karna", "sakta", "wala", "wale", "hoga", "abhi",
    "ye", "yeh", "acha", "achay", "achi", "kitna", "kis", "kyun", "aur", "bhi", "nahi", "hafta", "mahina", "saal",
}

# Words that are also tickers (Roman Urdu "bata" = tell); only a ticker when typed in capitals.
AMBIGUOUS_TICKERS = {"BATA", "POWER", "PSX"}

SECTOR_ALIASES = {
    "bank": "Commercial Banks", "banks": "Commercial Banks", "banking": "Commercial Banks",
    "e&p": "Oil & Gas Exploration Companies", "exploration": "Oil & Gas Exploration Companies",
    "omc": "Oil & Gas Marketing Companies", "it": "Technology & Communication",
    "tech": "Technology & Communication", "technology": "Technology & Communication",
    "auto": "Automobile Assembler", "car": "Automobile Assembler", "cars": "Automobile Assembler",
    "bijli": "Power Generation & Distribution", "ipp": "Power Generation & Distribution",
    "pharma": "Pharmaceuticals", "fertilizer": "Fertilizer", "fert": "Fertilizer", "khad": "Fertilizer",
    "steel": "Engineering", "food": "Food & Personal Care Products", "cement": "Cement",
    "refinery": "Refinery", "refineries": "Refinery", "textile": "Textile Composite",
    "insurance": "Insurance", "chemical": "Chemical", "chemicals": "Chemical",
}

# Question words that must not be matched against company names ("intraday" ~ "Int. Ind.").
STOP_WORDS = URDU_WORDS | {
    "batao", "bata", "liye", "share", "shares", "stock", "stocks", "intraday", "today", "tomorrow", "market",
    "sector", "sectors", "price", "signal", "buy", "sell", "best", "worst", "top", "week", "month", "year",
    "months", "haal", "about", "should", "what", "which", "tell", "more", "compare", "gainers", "losers",
    "avoid", "invest", "kaisi", "kaisa", "rahi", "chahiye", "lena", "karti", "karta", "profile", "business",
    "the", "and", "for", "with", "this", "that", "now", "next", "days", "session", "sessions", "term", "long",
    "short", "trade", "trading", "pick", "picks", "suggest", "recommend", "detail", "details", "ke", "se",
    "dividend", "profit", "eps", "do", "does", "how", "is", "are", "was", "me", "my", "i", "to", "in", "of",
}

GREETING = re.compile(r"^\s*(hi+|hello|hey|salam|assalam\w*|aoa|aslam\w*|good (morning|evening))\b", re.I)
HELP = re.compile(r"\b(help|madad|kya kar sakt\w*|what can you)\b", re.I)
BUY = re.compile(r"\b(buy|kharid\w*|lun|lu|lena|invest|best|top picks?|recommend\w*|suggest\w*|acha share|achay share|"
                 r"kon ?sa|kaun ?sa|konsa|shares? bata\w*|intraday|picks?)\b", re.I)
SELL = re.compile(r"\b(sell|bech\w*|avoid|bachna|worst|weak|kamzor|risky)\b", re.I)
MARKET = re.compile(r"\b(market|kse|index|indices|bazar|bazaar|psx today|outlook)\b", re.I)
GAINERS = re.compile(r"\b(gainers?|top gain\w*|barhay|bhare|up the most)\b", re.I)
LOSERS = re.compile(r"\b(losers?|gir\w*|down the most|loss wal\w*)\b", re.I)
ACTIVE = re.compile(r"\b(active|volume|zyada trade|most traded)\b", re.I)
SECTORS = re.compile(r"\b(sectors?|industr(y|ies))\b", re.I)
PROFILE = re.compile(r"\b(about|profile|business|kya karti|kya karta|ceo|chairman|auditor|fiscal|website|address)\b", re.I)


def is_urdu(text: str) -> bool:
    words = set(re.findall(r"[a-z]+", text.lower()))
    return len(words & URDU_WORDS) >= 1


def horizon_of(text: str) -> int | None:
    t = text.lower()
    if re.search(r"\b(12 ?months?|1 ?y(ea)?r|year|saal|long[ -]?term)\b", t):
        return 252
    if re.search(r"\b(6 ?months?|6 ?mahin\w*|chhe mahin\w*)\b", t):
        return 126
    if re.search(r"\b(3 ?months?|3 ?mahin\w*|teen mahin\w*|quarter)\b", t):
        return 63
    if re.search(r"\b(month|mahina|mahine|monthly|20 ?d(ays)?)\b", t):
        return 20
    if re.search(r"\b(week|hafta|hafte|weekly|5 ?d(ays)?|short[ -]?term)\b", t):
        return 5
    if re.search(r"\b(intraday|kal|tomorrow|next session|aaj|today|day trad\w*)\b", t):
        return 1
    return None


def _pct(v: Any, digits: int = 2) -> str:
    return "n/a" if v is None or pd.isna(v) else f"{v * 100:+.{digits}f}%"


def _num(v: Any) -> float | None:
    return None if v is None or pd.isna(v) else float(v)


def _str(v: Any) -> str | None:
    return None if v is None or (not isinstance(v, str) and pd.isna(v)) else str(v)


def _t(urdu: bool, en: str, ur: str) -> str:
    return ur if urdu else en


class Assistant:
    def __init__(self, store):
        self.store = store

    # ---- entry point -------------------------------------------------------------------
    def answer(self, message: str) -> dict:
        text = message.strip()
        urdu = is_urdu(text)
        as_of = self.store.eod["date"].max().date()

        if not text or GREETING.match(text) or HELP.search(text):
            return self._help(urdu, as_of, greeting=bool(GREETING.match(text)))

        sector = self._sector(text)
        symbols = self._tickers(text) or self._named(text)
        if symbols:
            return self._symbols(symbols, text, urdu, as_of)
        if SECTORS.search(text) and not sector:
            return self._sectors(text, urdu, as_of)
        if SELL.search(text):
            return self._picks("SELL", horizon_of(text), sector, urdu, as_of)
        if BUY.search(text):
            return self._picks("BUY", horizon_of(text), sector, urdu, as_of)
        if GAINERS.search(text) or LOSERS.search(text) or ACTIVE.search(text):
            kind = "gainers" if GAINERS.search(text) else "losers" if LOSERS.search(text) else "active"
            return self._movers(kind, urdu, as_of)
        if sector:
            return self._sector_detail(sector, urdu, as_of)
        if MARKET.search(text):
            return self._market(urdu, as_of)
        return self._llm_or_help(text, urdu, as_of)

    # ---- matching ----------------------------------------------------------------------
    def _tickers(self, text: str) -> list[str]:
        known = set(self.store.snapshot["symbol"])
        typed_caps = set(re.findall(r"[A-Z0-9]{2,}", text))
        out = []
        for tok in re.findall(r"[A-Za-z0-9]{2,}", text):
            sym = tok.upper()
            if sym in known and sym not in out and (sym not in AMBIGUOUS_TICKERS or tok in typed_caps):
                out.append(sym)
        return out[:3]

    def _named(self, text: str) -> list[str]:
        """Companies named in words ("Lucky Cement", "Meezan Bank"). A name only counts when it has a
        word besides a sector word: "cement sector" or "bank shares" ask about a sector, not a company."""
        words = [w for w in re.findall(r"[A-Za-z&.]+", text) if w.lower().strip(".") not in STOP_WORDS]
        sector_words = set(SECTOR_ALIASES) | {w for s in self.store.sectors["sector"]
                                              for w in re.findall(r"[a-z]{3,}", s.lower())}
        distinctive = [w for w in words if w.lower() not in sector_words]
        if not distinctive or not retrieval.find_symbols(" ".join(distinctive)):
            return []
        known = set(self.store.snapshot["symbol"])
        return [s for s in retrieval.find_symbols(" ".join(words)) if s in known]

    def _sector(self, text: str) -> str | None:
        sectors = set(self.store.sectors["sector"])
        t = text.lower()
        for word in re.findall(r"[a-z&]+", t):
            if word in SECTOR_ALIASES and SECTOR_ALIASES[word] in sectors:
                return SECTOR_ALIASES[word]
        for s in sorted(sectors, key=len, reverse=True):
            if s.lower() in t:
                return s
        return None

    def _horizons(self) -> list[int]:
        p = self.store.predictions
        return sorted(int(c.split("_")[1]) for c in p.columns if re.fullmatch(r"score_\d+", c))

    # ---- intents -----------------------------------------------------------------------
    def _help(self, urdu: bool, as_of, greeting: bool) -> dict:
        hello = _t(urdu, "Hello! ", "Assalam o Alaikum! ") if greeting else ""
        reply = hello + _t(
            urdu,
            f"I am Nova, the StockNova AI assistant. I answer from our own PSX data (latest session {as_of:%d %b %Y}) and the AI model. "
            "You can ask me for the top stocks to buy or avoid (for a week, a month or longer), how the market did "
            "today, the top gainers and losers, how a sector is doing, or about any listed company (e.g. OGDC, LUCK).",
            f"Main Nova hoon, StockNova ka AI assistant. Main apne PSX data (aakhri session {as_of:%d %b %Y}) aur AI model se jawab deta hoon. "
            "Aap mujh se pooch sakte hain: kaun se shares lene chahiye ya kin se bachna chahiye (1 hafta, 1 mahina ya "
            "zyada), aaj market kaisi rahi, top gainers/losers, kisi sector ka haal, ya kisi bhi company ke bare mein "
            "(jaise OGDC, LUCK).",
        )
        return self._reply(reply, [], as_of, "help", self._followups(urdu))

    def _picks(self, signal: str, horizon: int | None, sector: str | None, urdu: bool, as_of, n: int = 5) -> dict:
        available = self._horizons()
        if not available:
            return self._reply(_t(urdu, "AI predictions aren't available right now. Please try again later.",
                                  "AI predictions abhi available nahi. Baraye meherbani thori der baad try karein."), [], as_of, "help", [])
        note = ""
        h = horizon or 5
        if h not in available:
            fallback = 5 if 5 in available else available[0]
            note = _t(
                urdu,
                f"The {HORIZON_NAMES[h][0]} model has not been trained yet, so these are for the {HORIZON_NAMES[fallback][0]}. ",
                f"{HORIZON_NAMES[h][1].capitalize()} ka model abhi train nahi hua, is liye ye {HORIZON_NAMES[fallback][1]} ke liye hain. ",
            )
            h = fallback

        p = self.store.predictions
        if sector:
            p = p[p["sector"] == sector]
        p = p[p[f"signal_{h}"] == signal].sort_values(f"score_{h}", ascending=(signal == "SELL")).head(n)
        snap = self.store.snapshot.set_index("symbol")
        badges = self.store.health_badges

        rows = []
        for _, r in p.iterrows():
            m = snap.loc[r["symbol"]] if r["symbol"] in snap.index else None
            rows.append({
                "health": self._badge(badges, r["symbol"]),
                "symbol": r["symbol"], "company": r["company_name"], "price": _num(r["close"]),
                "change": None if m is None else _num(m["change_pct"]),
                "score": _num(r[f"score_{h}"]), "reason": self._reason(m, urdu),
                "signal": r[f"label_{h}"] if f"label_{h}" in r else signal.title(),
            })

        where = f" ({sector})" if sector else ""
        if not rows:
            reply = _t(urdu, f"No {signal} signals right now{where}.", f"Is waqt{where} koi {signal} signal nahi hai.")
            return self._reply(note + reply, [], as_of, "data", self._followups(urdu))

        band = p.iloc[0]
        exp, hit = _num(band.get(f"exp_return_{h}")), _num(band.get(f"exp_hit_{h}"))
        title = _t(urdu, f"Top stocks to {'buy' if signal == 'BUY' else 'avoid'}{where}",
                   f"{'Lene ke liye' if signal == 'BUY' else 'Bachne ke liye'} top shares{where}")
        if signal == "BUY":
            reply = _t(
                urdu,
                f"Based on Nova, our AI model, for the {HORIZON_NAMES[h][0]}, these stocks rank highest "
                f"among the 150 most liquid PSX stocks (data of {as_of:%d %b %Y}):",
                f"Nova, hamare AI model, ke mutabiq {HORIZON_NAMES[h][1]} ke liye ye shares 150 sab se liquid "
                f"PSX stocks mein sab se upar hain (data {as_of:%d %b %Y}):",
            )
        else:
            reply = _t(
                urdu,
                f"These stocks rank lowest for the {HORIZON_NAMES[h][0]}, i.e. the model expects them to lag the market "
                f"(data of {as_of:%d %b %Y}):",
                f"Ye shares {HORIZON_NAMES[h][1]} ke liye sab se neeche hain, yani model ke hisaab se ye market se "
                f"peeche reh sakte hain (data {as_of:%d %b %Y}):",
            )
        if exp is not None and hit is not None:
            reply += "\n\n" + _t(
                urdu,
                f"In past out-of-sample tests, stocks in this score band returned {_pct(exp)} on average over the "
                f"period and beat the market {hit * 100:.0f}% of the time. That is an average, not a promise.",
                f"Purane out-of-sample tests mein is score band ke shares ne is muddat mein average {_pct(exp)} return "
                f"diya aur {hit * 100:.0f}% dafa market ko beat kiya. Ye average hai, guarantee nahi.",
            )
        table = {
            "type": "table", "title": title,
            "columns": [
                {"key": "symbol", "label": "Symbol", "kind": "symbol"},
                {"key": "company", "label": "Company", "kind": "text"},
                {"key": "price", "label": "Price (Rs)", "kind": "price"},
                {"key": "change", "label": "1D Change", "kind": "pct"},
                {"key": "score", "label": "AI Score", "kind": "score"},
                {"key": "reason", "label": "Reason", "kind": "text"},
                {"key": "signal", "label": "Signal", "kind": "signal"},
                {"key": "health", "label": "Company health", "kind": "health"},
            ],
            "rows": rows,
        }
        follow = [_t(urdu, f"Tell me more about {rows[0]['symbol']}", f"{rows[0]['symbol']} ke bare mein batao")]
        follow += self._followups(urdu, exclude="buy" if signal == "BUY" else "sell")
        return self._reply(note + reply, [table], as_of, "data", follow, disclaimer=True)

    @staticmethod
    def _badge(badges: pd.DataFrame, sym: str) -> str | None:
        """Company health badge (SBP data, not a prediction); None when not rated."""
        if sym not in badges.index or pd.isna(badges.loc[sym, "health"]):
            return None
        return str(badges.loc[sym, "health"])

    def _reason(self, m: pd.Series | None, urdu: bool) -> str:
        if m is None:
            return ""
        bits = []
        d50, d200 = _num(m.get("dist_sma_50")), _num(m.get("dist_sma_200"))
        if d200 is not None:
            bits.append(_t(urdu, "Above 200-day avg" if d200 > 0 else "Below 200-day avg",
                           "200-day avg se upar" if d200 > 0 else "200-day avg se neeche"))
        r1m = _num(m.get("ret_1m"))
        if r1m is not None:
            bits.append(f"1M {_pct(r1m, 1)}")
        rsi = _num(m.get("rsi_14"))
        if rsi is not None:
            zone = " (overbought)" if rsi >= 70 else " (oversold)" if rsi <= 30 else ""
            bits.append(f"RSI {rsi:.0f}{zone}")
        pos = _num(m.get("pos_52w"))
        if pos is not None and pos >= 0.9:
            bits.append(_t(urdu, "near 52W high", "52W high ke qareeb"))
        elif pos is not None and pos <= 0.1:
            bits.append(_t(urdu, "near 52W low", "52W low ke qareeb"))
        return ", ".join(bits)

    def _market(self, urdu: bool, as_of) -> dict:
        rows = []
        try:
            off = self.store.indices_official
            for code, name in MAIN_INDICES.items():
                o = off[off["index"] == code].sort_values("date")
                if len(o):
                    last = o.iloc[-1]
                    rows.append({"index": name, "value": float(last["current"]), "change": float(last["change"]),
                                 "change_pct": float(last["change_pct"]) / 100})
        except FileNotFoundError:
            pass

        snap = self.store.snapshot
        traded = snap.dropna(subset=["change_pct"])
        up, down = int((traded["change_pct"] > 0).sum()), int((traded["change_pct"] < 0).sum())
        sec = self.store.sectors.dropna(subset=["change_pct"])
        best, worst = sec.loc[sec["change_pct"].idxmax()], sec.loc[sec["change_pct"].idxmin()]
        kse = next((r for r in rows if r["index"] == MAIN_INDICES["KSE100"]), None)

        lead = ""
        if kse:
            direction = _t(urdu, "rose" if kse["change"] > 0 else "fell", "upar gaya" if kse["change"] > 0 else "neeche aaya")
            lead = _t(
                urdu,
                f"On {as_of:%d %b %Y} the KSE-100 {direction} {abs(kse['change']):,.0f} points ({_pct(kse['change_pct'])}) to {kse['value']:,.0f}. ",
                f"{as_of:%d %b %Y} ko KSE-100 {abs(kse['change']):,.0f} points ({_pct(kse['change_pct'])}) {direction} aur {kse['value']:,.0f} par band hua. ",
            )
        reply = lead + _t(
            urdu,
            f"{up} stocks advanced and {down} declined. Best sector: {best['sector']} ({_pct(best['change_pct'])} median); "
            f"weakest: {worst['sector']} ({_pct(worst['change_pct'])}).\n\n"
            "Note: our AI ranks stocks against each other; it does not forecast the direction of the whole market.",
            f"{up} shares upar gaye aur {down} neeche. Sab se acha sector: {best['sector']} ({_pct(best['change_pct'])} median); "
            f"sab se kamzor: {worst['sector']} ({_pct(worst['change_pct'])}).\n\n"
            "Note: hamara AI shares ko aapas mein rank karta hai; poori market ki direction predict nahi karta.",
        )
        blocks = []
        if rows:
            blocks.append({
                "type": "table", "title": _t(urdu, "PSX indices", "PSX indices"),
                "columns": [
                    {"key": "index", "label": "Index", "kind": "text"},
                    {"key": "value", "label": "Value", "kind": "price"},
                    {"key": "change", "label": "Change", "kind": "signed"},
                    {"key": "change_pct", "label": "Change %", "kind": "pct"},
                ],
                "rows": rows,
            })
        return self._reply(reply, blocks, as_of, "data", self._followups(urdu, exclude="market"))

    def _movers(self, kind: str, urdu: bool, as_of, n: int = 5) -> dict:
        snap = self.store.snapshot
        snap = snap[(snap["volume"] >= 100_000)].dropna(subset=["change_pct"])
        if kind == "active":
            top = snap.sort_values("volume", ascending=False).head(n)
        else:
            top = snap.sort_values("change_pct", ascending=(kind == "losers")).head(n)
        titles = {"gainers": ("Top gainers", "Top gainers"), "losers": ("Top losers", "Top losers"),
                  "active": ("Most active (volume)", "Sab se zyada trade (volume)")}
        rows = [{"symbol": r["symbol"], "company": r["company_name"], "price": _num(r["close"]),
                 "change": _num(r["change_pct"]), "volume": int(r["volume"]), "signal": _str(r.get("signal_5"))}
                for _, r in top.iterrows()]
        reply = _t(urdu, f"{titles[kind][0]} on {as_of:%d %b %Y} (stocks with at least 100k shares traded):",
                   f"{as_of:%d %b %Y} ke {titles[kind][1]} (kam az kam 100k shares trade hue):")
        table = {
            "type": "table", "title": titles[kind][1 if urdu else 0],
            "columns": [
                {"key": "symbol", "label": "Symbol", "kind": "symbol"},
                {"key": "company", "label": "Company", "kind": "text"},
                {"key": "price", "label": "Price (Rs)", "kind": "price"},
                {"key": "change", "label": "1D Change", "kind": "pct"},
                {"key": "volume", "label": "Volume", "kind": "int"},
                {"key": "signal", "label": "AI (5D)", "kind": "signal"},
            ],
            "rows": rows,
        }
        return self._reply(reply, [table], as_of, "data", self._followups(urdu))

    def _sectors(self, text: str, urdu: bool, as_of, n: int = 8) -> dict:
        h = horizon_of(text)
        col, label = {5: ("ret_1w", "1W"), 20: ("ret_1m", "1M"), 63: ("ret_3m", "3M"),
                      126: ("ret_6m", "6M"), 252: ("ret_1y", "1Y")}.get(h, ("change_pct", "1D"))
        sec = self.store.sectors.dropna(subset=[col]).sort_values(col, ascending=False)
        rows = [{"sector": r["sector"], "change": _num(r[col]), "advancers": int(r["advancers"]),
                 "decliners": int(r["decliners"]), "best": r["best_symbol"]} for _, r in sec.head(n).iterrows()]
        worst = sec.iloc[-1]
        reply = _t(
            urdu,
            f"Best sectors by median stock return ({label}, data of {as_of:%d %b %Y}). Weakest: {worst['sector']} ({_pct(worst[col])}).",
            f"Median stock return ({label}, data {as_of:%d %b %Y}) ke hisaab se behtareen sectors. Sab se kamzor: {worst['sector']} ({_pct(worst[col])}).",
        )
        table = {
            "type": "table", "title": _t(urdu, "Top sectors", "Top sectors"),
            "columns": [
                {"key": "sector", "label": "Sector", "kind": "text"},
                {"key": "change", "label": f"{label} Change", "kind": "pct"},
                {"key": "advancers", "label": "Up (1D)", "kind": "int"},
                {"key": "decliners", "label": "Down (1D)", "kind": "int"},
                {"key": "best", "label": "Best stock (1D)", "kind": "symbol"},
            ],
            "rows": rows,
        }
        return self._reply(reply, [table], as_of, "data", self._followups(urdu))

    def _sector_detail(self, sector: str, urdu: bool, as_of) -> dict:
        s = self.store.sectors.set_index("sector").loc[sector]
        snap = self.store.snapshot
        members = snap[(snap["sector"] == sector) & (snap["traded_value_20"] > 0)]
        members = members.sort_values("traded_value_20", ascending=False).head(8)
        rows = [{"symbol": r["symbol"], "company": r["company_name"], "price": _num(r["close"]),
                 "change": _num(r["change_pct"]), "ret_1m": _num(r["ret_1m"]), "signal": _str(r.get("signal_5"))}
                for _, r in members.iterrows()]
        reply = _t(
            urdu,
            f"{sector} ({int(s['stocks'])} traded stocks), median returns: 1D {_pct(s['change_pct'])}, "
            f"1W {_pct(s['ret_1w'])}, 1M {_pct(s['ret_1m'])}, YTD {_pct(s['ret_ytd'])}. "
            f"Today {int(s['advancers'])} rose and {int(s['decliners'])} fell. Largest stocks by trading:",
            f"{sector} ({int(s['stocks'])} traded shares), median return: 1D {_pct(s['change_pct'])}, "
            f"1W {_pct(s['ret_1w'])}, 1M {_pct(s['ret_1m'])}, YTD {_pct(s['ret_ytd'])}. "
            f"Aaj {int(s['advancers'])} upar gaye aur {int(s['decliners'])} neeche. Sab se zyada trade hone wale shares:",
        )
        table = {
            "type": "table", "title": sector,
            "columns": [
                {"key": "symbol", "label": "Symbol", "kind": "symbol"},
                {"key": "company", "label": "Company", "kind": "text"},
                {"key": "price", "label": "Price (Rs)", "kind": "price"},
                {"key": "change", "label": "1D", "kind": "pct"},
                {"key": "ret_1m", "label": "1M", "kind": "pct"},
                {"key": "signal", "label": "AI (5D)", "kind": "signal"},
            ],
            "rows": rows,
        }
        follow = [_t(urdu, f"Best {sector} stocks to buy", f"{sector} mein konsa share lun?")] + self._followups(urdu)
        return self._reply(reply, [table], as_of, "data", follow)

    def _symbols(self, symbols: list[str], text: str, urdu: bool, as_of) -> dict:
        if PROFILE.search(text) and len(symbols) == 1:
            profile = self._profile(symbols[0], urdu, as_of)
            if profile:
                return profile
        snap = self.store.snapshot.set_index("symbol")
        preds = self.store.predictions.set_index("symbol")
        companies = self.store.companies
        badges = self.store.health_badges
        horizons = [h for h in self._horizons() if h in (5, 20)] or self._horizons()[:2]

        paragraphs, rows = [], []
        for sym in symbols:
            m = snap.loc[sym]
            p = preds.loc[sym] if sym in preds.index else None
            company = companies.get(sym)
            pe = _num(sp.pe_ratio(m["close"], company))
            row = {"symbol": sym, "company": m["company_name"], "price": _num(m["close"]),
                   "change": _num(m["change_pct"]), "ret_1m": _num(m["ret_1m"]), "ret_1y": _num(m["ret_1y"]), "pe": pe}
            for h in horizons:
                row[f"signal_{h}"] = None if p is None else _str(p.get(f"label_{h}", p.get(f"signal_{h}")))
            row["health"] = self._badge(badges, sym)
            rows.append(row)

            line = _t(
                urdu,
                f"**{sym}** ({m['company_name']}, {m['sector']}) closed at Rs {m['close']:,.2f} ({_pct(m['change_pct'])}) on {as_of:%d %b %Y}; "
                f"1M {_pct(m['ret_1m'])}, 1Y {_pct(m['ret_1y'])}" + (f", P/E {pe:.1f}" if pe else "") + ".",
                f"**{sym}** ({m['company_name']}, {m['sector']}) {as_of:%d %b %Y} ko Rs {m['close']:,.2f} ({_pct(m['change_pct'])}) par band hua; "
                f"1M {_pct(m['ret_1m'])}, 1Y {_pct(m['ret_1y'])}" + (f", P/E {pe:.1f}" if pe else "") + ".",
            )
            if p is None:
                line += " " + _t(urdu, "It is outside the 150 most liquid stocks, so the AI model does not rate it.",
                                 "Ye 150 sab se liquid shares mein nahi, is liye AI model is ko rate nahi karta.")
            else:
                parts = [f"{HORIZON_NAMES[h][1 if urdu else 0]}: {p.get(f'label_{h}')} (score {p.get(f'score_{h}'):.0f}/100)"
                         for h in horizons if pd.notna(p.get(f"score_{h}"))]
                line += " " + _t(urdu, "AI view, ", "AI rai, ") + "; ".join(parts) + "."
            if row["health"]:
                year = int(badges.loc[sym, "health_year"])
                line += " " + _t(
                    urdu,
                    f"Company health (State Bank data, FY{year}, vs sector peers): {row['health']}. "
                    "This describes the company; it is not part of the AI signal.",
                    f"Company health (State Bank data, FY{year}, sector ki companies ke muqable mein): {row['health']}. "
                    "Ye company ki haalat batata hai, AI signal ka hissa nahi.",
                )
            if len(symbols) == 1:
                reason = self._reason(m, urdu)
                if reason:
                    line += f"\n\n{_t(urdu, 'Technicals', 'Technicals')}: {reason}."
                news = self._news(sym, urdu, as_of)
                if news:
                    line += f"\n\n{news}"
            paragraphs.append(line)

        columns = [
            {"key": "symbol", "label": "Symbol", "kind": "symbol"},
            {"key": "company", "label": "Company", "kind": "text"},
            {"key": "price", "label": "Price (Rs)", "kind": "price"},
            {"key": "change", "label": "1D", "kind": "pct"},
            {"key": "ret_1m", "label": "1M", "kind": "pct"},
            {"key": "ret_1y", "label": "1Y", "kind": "pct"},
            {"key": "pe", "label": "P/E", "kind": "ratio"},
        ] + [{"key": f"signal_{h}", "label": f"AI ({'1W' if h == 5 else '1M' if h == 20 else f'{h}D'})", "kind": "signal"}
             for h in horizons] + [{"key": "health", "label": "Company health", "kind": "health"}]
        table = {"type": "table", "title": _t(urdu, "Summary", "Khulasa"), "columns": columns, "rows": rows}
        follow = [_t(urdu, f"What does {symbols[0]} do?", f"{symbols[0]} kya karti hai?")] + self._followups(urdu)
        return self._reply("\n\n".join(paragraphs), [table], as_of, "data", follow, disclaimer=True)

    def _news(self, sym: str, urdu: bool, as_of, n: int = NEWS_ITEMS) -> str | None:
        """Newest articles naming the company, as a list with links (None when there are none)."""
        since = pd.Timestamp(as_of, tz="UTC") - pd.Timedelta(days=NEWS_DAYS)
        articles = [a for a in self.store.company_news.get(sym, []) if a["published"] >= since][:n]
        if not articles:
            return None
        head = _t(urdu, "**Recent news**", "**Haal ki khabrein**")
        lines = [f"- {a['published']:%d %b}, {a['source']}: [{a['title']}]({a['link']})" for a in articles]
        return "\n".join([head, *lines])

    def _profile(self, sym: str, urdu: bool, as_of) -> dict | None:
        company = self.store.companies.get(sym)
        if not company or not company.get("profile"):
            return None
        prof = company["profile"]
        desc = (prof.get("description") or "").strip()
        if len(desc) > 600:
            desc = desc[:600].rsplit(". ", 1)[0] + "."
        people = prof.get("key_people") or []
        rows = [{"field": p.get("role"), "value": p.get("name")} for p in people[:4]]
        for key, label in [("auditor", "Auditor"), ("fiscal_year_end", "Fiscal year end"), ("website", "Website")]:
            if prof.get(key):
                rows.append({"field": label, "value": prof[key]})
        intro = _t(urdu, f"From the PSX company page (fetched {company.get('fetched_on')}):",
                   f"PSX company page se (fetched {company.get('fetched_on')}):")
        table = {"type": "table", "title": f"{sym} profile",
                 "columns": [{"key": "field", "label": "", "kind": "text"}, {"key": "value", "label": "", "kind": "text"}],
                 "rows": rows}
        follow = [_t(urdu, f"Should I buy {sym}?", f"Kya {sym} lena chahiye?")] + self._followups(urdu)
        return self._reply(f"{intro}\n\n{desc}", [table], as_of, "data", follow)

    def _llm_or_help(self, text: str, urdu: bool, as_of) -> dict:
        try:
            installed = llm.available_models()
        except Exception:
            installed = []
        model = next((m for m in LLM_MODELS if m in installed), installed[0] if installed else None)
        if model:
            try:
                messages, _ = retrieval.build_messages(text)
                reply = llm.chat(model, messages, timeout=120)
                return self._reply(reply.text, [], as_of, f"llm:{model}", self._followups(urdu), disclaimer=True)
            except Exception:
                pass
        reply = _t(
            urdu,
            "I could not match that question to our data. Try asking about a company (e.g. \"OGDC\"), a sector "
            "(\"cement sector\"), the market today, or the top stocks to buy or avoid.",
            "Ye sawal main apne data se match nahi kar saka. Kisi company (jaise \"OGDC\"), sector (\"cement sector\"), "
            "aaj ki market, ya lene/bachne wale top shares ke bare mein poochiye.",
        )
        return self._reply(reply, [], as_of, "help", self._followups(urdu))

    # ---- helpers -----------------------------------------------------------------------
    def _followups(self, urdu: bool, exclude: str | None = None) -> list[str]:
        options = {
            "buy": _t(urdu, "Top stocks to buy this week", "Is hafte kaun se shares lun?"),
            "market": _t(urdu, "How was the market today?", "Aaj market kaisi rahi?"),
            "sell": _t(urdu, "Which stocks should I avoid?", "Kin shares se bachna chahiye?"),
            "sectors": _t(urdu, "Best sectors this month", "Is mahine ke best sectors"),
        }
        return [v for k, v in options.items() if k != exclude][:3]

    @staticmethod
    def _reply(text: str, blocks: list[dict], as_of, source: str, followups: list[str], disclaimer: bool = False) -> dict:
        return {
            "reply": text, "blocks": blocks, "as_of": as_of, "source": source, "followups": followups,
            "disclaimer": ("AI signals are probabilities from historical patterns, not investment advice. "
                           "Please do your own research before investing.") if disclaimer else None,
        }
