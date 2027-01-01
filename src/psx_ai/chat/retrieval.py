"""Find the knowledge cards relevant to a question and build the prompt.

First version: match stock symbols and company names mentioned in the question. Semantic
(embedding) search for questions that name no company comes later.
"""

from __future__ import annotations

import json
import re
from functools import lru_cache
from pathlib import Path

from psx_ai.config import data_path

MAX_CARDS = 3

SYSTEM_PROMPT = """You are Nova, the AI assistant of StockNova, for investors on the Pakistan Stock Exchange.

Rules:
1. Use ONLY the facts in the CONTEXT below. Never invent numbers, names or dates.
2. If the CONTEXT does not contain the answer, say clearly that you do not have that
   information (in Roman Urdu: "Mere paas ye maloomat nahi hai").
3. Reply in the same language and script as the question. If the question is in Roman Urdu,
   answer in Roman Urdu (Urdu written in English letters).
4. Quote the key numbers exactly as written in the CONTEXT and mention the data date.
5. AI signals are probabilities, not certainties. Do not promise profits. When asked whether
   to buy or sell, summarise the facts and the AI signal, then remind the user that this is
   not investment advice.
6. Keep answers short: at most about 120 words.
7. When you mention news, give its date and source (Dawn or Business Recorder) as written in
   the CONTEXT. A news sentiment is a simple word-list score, not a verdict on the company.
"""


def knowledge_dir() -> Path:
    return data_path("processed") / "knowledge"


@lru_cache(maxsize=1)
def _index() -> list[dict]:
    path = knowledge_dir() / "index.json"
    return json.loads(path.read_text(encoding="utf-8"))["companies"] if path.exists() else []


def find_symbols(question: str) -> list[str]:
    """Symbols mentioned by ticker (e.g. 'OGDC') or by a distinctive company name word."""
    q_upper = question.upper()
    tokens = set(re.findall(r"[A-Z0-9]+", q_upper))
    found = [c["symbol"] for c in _index() if c["symbol"] in tokens]
    if found:
        return found[:MAX_CARDS]

    # No ticker: score companies by how many words of their name appear in the question and
    # keep the best-scoring ones ("Lucky Cement" -> LUCK, not every cement company).
    q_words = set(re.findall(r"[a-z]{4,}", question.lower())) | (set(re.findall(r"[a-z]{3}", question.lower())) & {"pak", "oil", "gas"})
    scores = {}
    for c in _index():
        name_words = set(re.findall(r"[a-z]{3,}", (c.get("company_name") or "").lower()))
        score = sum(
            (GENERIC_WEIGHT if w in GENERIC_NAME_WORDS else 1.0)
            for w in name_words if any(_same_word(w, q) for q in q_words)
        )
        if score >= 1.0:  # at least one distinctive word
            scores[c["symbol"]] = score
    if not scores:
        return []
    best = max(scores.values())
    return [s for s, n in scores.items() if n == best][:MAX_CARDS]


# Words in many company names: they only break ties between otherwise equal matches.
GENERIC_NAME_WORDS = {"ltd", "limited", "company", "pakistan", "pak", "industries", "ind", "corp", "corporation"}
GENERIC_WEIGHT = 0.25


def _same_word(name_word: str, q_word: str) -> bool:
    """PSX abbreviates names ("Fauji Fert", "Oil & Gas Dev", "Engro Fertert"), so words match
    when one starts with the other or they share their first 4 letters."""
    if name_word == q_word:
        return True
    shared = len(re.match(r"^(\w*)", "".join(a if a == b else " " for a, b in zip(name_word, q_word))).group(1))
    return shared >= min(4, len(name_word), len(q_word)) and min(len(name_word), len(q_word)) >= 3


def load_card(symbol: str) -> str | None:
    path = knowledge_dir() / "cards" / f"{symbol}.md"
    return path.read_text(encoding="utf-8") if path.exists() else None


def build_messages(question: str) -> tuple[list[dict], list[str]]:
    symbols = find_symbols(question)
    cards = [c for c in (load_card(s) for s in symbols) if c]
    context = "\n\n---\n\n".join(cards) if cards else "(no company information found for this question)"
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": f"CONTEXT:\n{context}\n\nQUESTION: {question}"},
    ]
    return messages, symbols
