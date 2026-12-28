"""Phase 7b: FinBERT fine-tune test set-up (no model needed)."""

import pandas as pd
import pytest

from psx_ai.news import finetune as ft


def test_group_key_joins_templates():
    a = ft.group_key("Gold price per tola rises Rs3,200 to Rs432,336 in Pakistan")
    b = ft.group_key("Gold price per tola rises Rs1,400 in Pakistan")
    assert a != b  # different wording stays apart
    assert ft.group_key("Thai baht/US dollar weaker on Monday") == ft.group_key("Thai baht/US dollar weaker on Friday")
    assert ft.group_key("KSE-100 gains 1.6pc") == ft.group_key("KSE-100 gains 2.4pc")


def _labels(tmp_path, labels, review=None):
    n = len(labels)
    df = pd.DataFrame({"#": range(1, n + 1), "Headline": [f"headline {i}" for i in range(n)], "Source": "Dawn",
                       "Date": "2026-11-01", "Label": labels, "Note (optional)": None,
                       "id": [f"https://x/{i}" for i in range(n)]})
    path = tmp_path / "labels.xlsx"
    with pd.ExcelWriter(path) as w:
        df.to_excel(w, sheet_name="Labels", index=False)
        if review is not None:
            review.to_excel(w, sheet_name="Dobara dekhein", index=False)
    return path


def test_load_labels_rejects_blank(tmp_path):
    with pytest.raises(ValueError):
        ft.load_labels(_labels(tmp_path, ["Positive", None, "Neutral"]))
    df = ft.load_labels(_labels(tmp_path, ["Positive", " Negative ", "Neutral"]))
    assert df["label"].tolist() == ["Positive", "Negative", "Neutral"]


def test_review_left_counts_only_unchanged(tmp_path):
    review = pd.DataFrame({"#": [1, 2], "Headline": ["a", "b"], "Aap ka label": ["Positive", "Neutral"],
                           "Rule ke hisaab se": ["Neutral", "Negative"], "Rule": ["R10", "R3"]})
    path = _labels(tmp_path, ["Neutral", "Neutral", "Positive"], review)  # row 1 changed to the rule, row 2 kept
    assert ft.review_left(path) == 1


def test_folds_keep_templates_together():
    titles = [f"Gold price per tola rises Rs{i},000 in Pakistan" for i in range(10)] + [f"story {w}" for w in "abcdefghijklmnopqrst"]
    labels = ["Negative"] * 10 + ["Positive", "Neutral"] * 10
    df = pd.DataFrame({"title": titles, "label": labels})
    folds = ft.make_folds(df, 5, 42)
    assert (folds >= 0).all()
    assert len(set(folds[:10])) == 1  # one template, one fold


def _res(words, tuned, folds):
    truth = ["Positive", "Neutral", "Negative"] * (len(folds) // 3)
    return pd.DataFrame({"label": truth, "pred_words": words, "pred_asis": words, "pred_tuned": tuned, "fold": folds})


def test_pass_rule_needs_gain_and_folds():
    c = {"min_folds_better": 4}
    folds = [k for k in range(5) for _ in range(6)]
    truth = ["Positive", "Neutral", "Negative"] * 10
    all_neutral = ["Neutral"] * 30
    r = ft.evaluate(_res(all_neutral, truth, folds), c)
    assert r["passed"] and r["folds_better"] == 5
    # big pooled gain but only in two folds: not passed
    tuned = [t if f < 2 else "Neutral" for t, f in zip(truth, folds)]
    r = ft.evaluate(_res(all_neutral, tuned, folds), c)
    assert r["folds_better"] == 2 and not r["passed"]
    # better everywhere but by less than min_f1_gain: not passed
    r = ft.evaluate(_res(truth, truth, folds), c)
    assert r["gain"] == 0 and not r["passed"]
