"""Headline sentiment with FinBERT, run locally (Phase 7), and its check against the word list.

FinBERT (ProsusAI/finbert) is a BERT model trained on financial news sentences; it gives
probabilities for positive, negative and neutral. The weights live in models/finbert (downloaded
once from Hugging Face); nothing is sent to an outside service. Licence: CC BY-NC-SA 4.0,
non-commercial use only.

``evaluate`` compares FinBERT and the word list in psx_ai.news.feeds on hand-labelled headlines
(data/processed/news_sentiment_labels.csv) and writes reports/news_sentiment_evaluation.md. The
rule for switching the news page to FinBERT is in configs/data.yaml (news.sentiment).

Usage::

    python -m psx_ai.news.sentiment            # evaluate on the labelled sample
"""

from __future__ import annotations

from datetime import datetime
from functools import lru_cache

import pandas as pd
from sklearn.metrics import accuracy_score, confusion_matrix, f1_score

from psx_ai.config import PROJECT_ROOT, data_path, load_config
from psx_ai.logging_utils import get_logger
from psx_ai.news.feeds import tag

log = get_logger(__name__)

LABELS = ["Positive", "Neutral", "Negative"]


def _cfg() -> dict:
    return load_config("data")["news"]["sentiment"]


@lru_cache(maxsize=1)
def _model():
    from transformers import AutoModelForSequenceClassification, AutoTokenizer

    path = PROJECT_ROOT / _cfg()["model_dir"]
    tok = AutoTokenizer.from_pretrained(path)
    model = AutoModelForSequenceClassification.from_pretrained(path).eval()
    return tok, model


def available() -> bool:
    """True when the FinBERT weights and the transformers library are present."""
    try:
        import transformers  # noqa: F401
    except ImportError:
        return False
    return (PROJECT_ROOT / _cfg()["model_dir"] / "config.json").exists()


def finbert(texts: list[str]) -> pd.DataFrame:
    """Probabilities, label and score (positive - negative) for each text."""
    import torch

    tok, model = _model()
    id2label = {int(k): v.capitalize() for k, v in model.config.id2label.items()}
    rows = []
    size = _cfg()["batch_size"]
    for i in range(0, len(texts), size):
        batch = tok(texts[i: i + size], padding=True, truncation=True, max_length=96, return_tensors="pt")
        with torch.no_grad():
            probs = torch.softmax(model(**batch).logits, dim=-1).numpy()
        for p in probs:
            d = {f"p_{id2label[j].lower()}": float(p[j]) for j in range(len(p))}
            d["label"] = id2label[int(p.argmax())]
            d["score"] = d["p_positive"] - d["p_negative"]
            rows.append(d)
    return pd.DataFrame(rows)


def word_list(titles: list[str]) -> list[str]:
    """The current news-page method (psx_ai.news.feeds.tag) on headlines alone."""
    return [tag({"title": t, "summary": ""}, set())["sentiment"] for t in titles]


def evaluate() -> dict:
    cfg = _cfg()
    sample = pd.read_csv(data_path("processed") / cfg["labels_file"])
    truth = sample["label"].tolist()
    preds = {"word list": word_list(sample["title"].tolist()), "FinBERT": finbert(sample["title"].tolist())["label"].tolist()}
    scores = {name: {"macro_f1": f1_score(truth, p, labels=LABELS, average="macro"), "accuracy": accuracy_score(truth, p)}
              for name, p in preds.items()}
    gain = scores["FinBERT"]["macro_f1"] - scores["word list"]["macro_f1"]
    adopt = gain >= cfg["min_f1_gain"]

    lines = ["# News headline sentiment: word list vs FinBERT", "",
             f"Generated {datetime.now():%Y-%m-%d %H:%M}. {len(sample)} randomly drawn headlines from "
             "data/processed/news.parquet, labelled by hand (Positive / Neutral / Negative towards the subject of "
             f"the headline; labelled by: {sample['labelled_by'].iloc[0]}). Rule fixed before the evaluation: "
             f"FinBERT replaces the word list if its macro-F1 is at least {cfg['min_f1_gain']} higher.", "",
             f"Labels: {sample['label'].value_counts().to_dict()}", "",
             pd.DataFrame(scores).T.to_markdown(floatfmt=".3f"), "",
             f"**Macro-F1 gain: {gain:+.3f}. Decision: {'use FinBERT' if adopt else 'keep the word list'}.**", ""]
    for name, p in preds.items():
        cm = pd.DataFrame(confusion_matrix(truth, p, labels=LABELS), index=[f"true {x}" for x in LABELS],
                          columns=[f"pred {x}" for x in LABELS])
        lines += [f"## {name}: confusion matrix", "", cm.to_markdown(), ""]
    wrong = sample.assign(word_list=preds["word list"], finbert=preds["FinBERT"])
    wrong = wrong[(wrong["word_list"] != wrong["label"]) | (wrong["finbert"] != wrong["label"])]
    lines += ["## Headlines where a method disagrees with the label", "",
              wrong[["title", "label", "word_list", "finbert"]].to_markdown(index=False), ""]
    path = PROJECT_ROOT / "reports" / "news_sentiment_evaluation.md"
    path.write_text("\n".join(lines), encoding="utf-8")
    log.info("Word list %s; FinBERT %s; gain %+.3f -> %s", scores["word list"], scores["FinBERT"], gain,
             "use FinBERT" if adopt else "keep the word list")
    return {"scores": scores, "gain": gain, "adopt": adopt}


def main() -> None:
    evaluate()


if __name__ == "__main__":
    main()
