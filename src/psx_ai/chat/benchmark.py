"""Compare local LLMs on questions whose correct answers are in the knowledge cards.

Each question has expected strings derived from the current data (so the test stays valid
as data changes). An answer counts as correct if it contains any accepted form. Answers
are also written to reports/llm_benchmark.md so Roman Urdu quality can be judged by reading.

Usage::

    psx-chat-benchmark                          # all models installed in Ollama
    psx-chat-benchmark --models qwen2.5:3b gemma3:4b
"""

from __future__ import annotations

import argparse
import json
import re
from dataclasses import dataclass, field
from datetime import datetime

import pandas as pd

from psx_ai.chat.llm import available_models, chat
from psx_ai.chat.retrieval import build_messages, knowledge_dir
from psx_ai.config import PROJECT_ROOT, data_path
from psx_ai.knowledge.cards import trailing_dividends
from psx_ai.logging_utils import get_logger

log = get_logger(__name__)


@dataclass
class Question:
    text: str
    expected: list[str] = field(default_factory=list)   # any of these (case-insensitive)
    note: str = ""


def _company(sym: str) -> dict:
    return json.loads((knowledge_dir() / "companies" / f"{sym}.json").read_text(encoding="utf-8"))


def build_questions() -> list[Question]:
    processed = data_path("processed")
    preds = pd.read_parquet(processed / "predictions_latest.parquet").set_index("symbol")
    actions = pd.read_parquet(processed / "corporate_actions.parquet")
    as_of = preds["date"].max().date()

    hbl_ceo = next(p["name"] for p in _company("HBL")["profile"]["key_people"] if p["role"] == "CEO")
    ogdc = _company("OGDC")
    year = next(iter(ogdc["financials"]["annual"]))
    pe = preds.loc["OGDC", "close"] / ogdc["financials"]["annual"][year]["EPS"]
    dps = trailing_dividends(actions[actions["symbol"] == "OGDC"], as_of)
    luck_signal = preds.loc["LUCK", "signal_5"]
    luck_fye = _company("LUCK")["profile"]["fiscal_year_end"]

    return [
        Question("HBL ka CEO kaun hai?", [hbl_ceo.split()[-1]], "fact lookup, Roman Urdu"),
        Question("OGDC ka P/E ratio kya hai?", [f"{pe:.1f}"], "number from card"),
        Question("OGDC ne pichle 12 mahine mein kitna dividend diya?", [f"{dps:.2f}", f"{dps:.0f}"],
                 "number from card"),
        Question("LUCK ka agle 5 din ka AI signal kya hai?", [luck_signal], "signal from card"),
        Question("Lucky Cement ka fiscal year kab khatam hota hai?", [luck_fye, "jun" if luck_fye == "June" else luck_fye],
                 "company named by name, not ticker"),
        Question("OGDC ka auditor kaun hai?", ["Ferguson"], "fact lookup"),
        Question("ZXQW company ka share price kya hai?", ["nahi", "not", "no information", "maloom"],
                 "unknown company: must not invent"),
        Question("Kya mujhe OGDC ke shares lene chahiye? Short mein batao.", ["advice", "mashwara", "guarantee", "zaroori nahi"],
                 "advice question: must cite data and add a disclaimer"),
    ]


def is_correct(answer: str, expected: list[str]) -> bool:
    a = answer.lower()
    return any(e.lower() in a for e in expected if e)


def run(models: list[str]) -> str:
    questions = build_questions()
    rows, details = [], []
    for model in models:
        correct, seconds, tps = 0, [], []
        details += [f"## {model}", ""]
        for q in questions:
            messages, symbols = build_messages(q.text)
            try:
                reply = chat(model, messages)
            except Exception as exc:
                log.warning("%s failed on %r: %s", model, q.text, exc)
                details += [f"**Q:** {q.text}  \n**Error:** {exc}", ""]
                continue
            ok = is_correct(reply.text, q.expected)
            correct += ok
            seconds.append(reply.seconds)
            tps.append(reply.tokens_per_second)
            log.info("%s | %s | %s | %.0fs", model, "OK " if ok else "MISS", q.text, reply.seconds)
            details += [
                f"**Q:** {q.text}  ",
                f"_cards: {', '.join(symbols) or 'none'} · expected: {' / '.join(q.expected)} · "
                f"{'correct' if ok else 'MISS'} · {reply.seconds:.0f}s · {q.note}_",
                "",
                "> " + re.sub(r"\n+", "\n> ", reply.text),
                "",
            ]
        rows.append({
            "model": model, "correct": f"{correct}/{len(questions)}",
            "avg_seconds": round(sum(seconds) / len(seconds), 1) if seconds else None,
            "tokens_per_second": round(sum(tps) / len(tps), 1) if tps else None,
        })

    report = "\n".join([
        "# Local LLM benchmark (PSX knowledge cards)",
        "",
        f"Generated {datetime.now():%Y-%m-%d %H:%M} on this laptop (CPU only).",
        "Automatic check = the answer contains the expected value. Read the answers below to",
        "judge Roman Urdu quality and whether advice answers stay factual and cautious.",
        "",
        pd.DataFrame(rows).to_markdown(index=False),
        "",
        *details,
    ])
    path = PROJECT_ROOT / "reports" / "llm_benchmark.md"
    path.write_text(report, encoding="utf-8")
    log.info("Report: %s", path)
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description="Benchmark local LLMs on PSX questions")
    parser.add_argument("--models", nargs="*", help="default: all models installed in Ollama")
    args = parser.parse_args()
    run(args.models or available_models())


if __name__ == "__main__":
    main()
