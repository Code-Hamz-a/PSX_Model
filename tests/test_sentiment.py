import pytest

from psx_ai.news import sentiment


def test_word_list_on_headlines():
    out = sentiment.word_list(["PSX: stocks surge, KSE-100 gains nearly 2%", "Gold price per tola drops Rs6,500",
                               "Thai baht/US dollar steady on Tuesday"])
    assert out == ["Positive", "Negative", "Neutral"]


@pytest.mark.skipif(not sentiment.available(), reason="FinBERT weights or transformers not installed")
def test_finbert_scores_are_probabilities():
    out = sentiment.finbert(["Stocks rallied and the rupee gained.", "Company reports a heavy loss."])
    probs = out[["p_positive", "p_negative", "p_neutral"]].sum(axis=1)
    assert ((probs - 1).abs() < 1e-5).all()
    assert out["label"].iloc[0] == "Positive" and out["label"].iloc[1] == "Negative"
