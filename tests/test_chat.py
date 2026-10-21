import pytest

from psx_ai.chat import retrieval
from psx_ai.chat.benchmark import is_correct

INDEX = [
    {"symbol": "LUCK", "company_name": "Lucky Cement"},
    {"symbol": "LCI", "company_name": "Lucky Core Ind."},
    {"symbol": "DGKC", "company_name": "D.G.K.Cement"},
    {"symbol": "FFC", "company_name": "Fauji Fert"},
    {"symbol": "FFL", "company_name": "Fauji Foods Ltd"},
    {"symbol": "EFERT", "company_name": "Engro Fertert"},
    {"symbol": "EPCL", "company_name": "Engro Polymer"},
    {"symbol": "PPL", "company_name": "Pak Petroleum"},
    {"symbol": "APL", "company_name": "Attock Petroleum"},
    {"symbol": "OGDC", "company_name": "Oil & Gas Dev"},
]


@pytest.fixture(autouse=True)
def fake_index(monkeypatch):
    monkeypatch.setattr(retrieval, "_index", lambda: INDEX)


@pytest.mark.parametrize("question, symbols", [
    ("OGDC ka P/E kya hai?", ["OGDC"]),                    # ticker
    ("Lucky Cement ka fiscal year?", ["LUCK"]),             # full name beats 'cement' alone
    ("Lucky ka profit?", ["LUCK", "LCI"]),                 # genuinely ambiguous: both
    ("Fauji Fertilizer ka dividend?", ["FFC"]),            # 'Fert' abbreviation
    ("Engro Fertilizer ka signal", ["EFERT"]),
    ("Pakistan Petroleum ka EPS", ["PPL"]),                # 'Pak' breaks the petroleum tie
    ("Oil and Gas Development ka P/E", ["OGDC"]),
    ("Kya mujhe share lena chahiye?", []),                 # no company named
])
def test_find_symbols(question, symbols):
    assert sorted(retrieval.find_symbols(question)) == sorted(symbols)


def test_prompt_contains_rules_and_context(monkeypatch):
    monkeypatch.setattr(retrieval, "load_card", lambda s: f"# {s} card")
    messages, symbols = retrieval.build_messages("OGDC ka auditor kaun hai?")
    assert symbols == ["OGDC"]
    assert "Use ONLY the facts" in messages[0]["content"]
    assert "# OGDC card" in messages[1]["content"]


def test_no_context_is_explicit(monkeypatch):
    messages, _ = retrieval.build_messages("ZXQW ka price?")
    assert "no company information found" in messages[1]["content"]


def test_is_correct_matches_any_form():
    assert is_correct("OGDC ka P/E 5.3 hai (19 Oct)", ["5.3"])
    assert not is_correct("P/E 7.1 hai", ["5.3"])
    assert is_correct("Mere paas ye maloomat NAHI hai", ["nahi", "not"])
