import json
from datetime import datetime

import numpy as np
import pandas as pd
import pytest
from fastapi.testclient import TestClient

from psx_ai.api.main import PKT, app, get_store, market_status
from psx_ai.api.store import DataStore


@pytest.fixture
def client(tmp_path):
    processed, models = tmp_path / "processed", tmp_path / "models"
    processed.mkdir()
    dates = pd.bdate_range("2026-01-01", periods=30)
    rows = []
    for sym, base, vol in [("AAA", 100.0, 50_000), ("BBB", 50.0, 20_000), ("CCC", 10.0, 900_000)]:
        for i, d in enumerate(dates):
            close = base * (1 + 0.01 * i) if sym != "BBB" else base * (1 - 0.01 * i)
            rows.append({
                "date": d, "symbol": sym, "company_name": f"{sym} Ltd",
                "open": close, "high": close * 1.01, "low": close * 0.99, "close": close,
                "volume": vol, "ldcp": close / (1.01 if sym != "BBB" else 0.99),
                "adj_open": close, "adj_high": close * 1.01, "adj_low": close * 0.99,
                "adj_close": close, "traded": True,
            })
    pd.DataFrame(rows).to_parquet(processed / "eod_equities.parquet")
    pd.DataFrame({
        "symbol": ["AAA", "BBB", "CCC"], "company_name": ["AAA Ltd", "BBB Ltd", "CCC Ltd"],
        "sector": ["Cement", "Banks", "Power"], "is_active": True, "avg_volume": [5e4, 2e4, 9e5],
    }).to_parquet(processed / "symbols.parquet")
    feats = pd.DataFrame(rows)[["date", "symbol"]].assign(
        in_universe=True, mkt_ret_1=0.001, rsi_14=55.0, dist_sma_50=0.02, dist_sma_200=np.nan,
        pos_52w=0.7, vol_20=0.015, ret_5=0.01, ret_20=0.05,
    )
    feats.to_parquet(processed / "features.parquet")
    pd.DataFrame({
        "date": dates[-1], "symbol": ["AAA", "BBB", "CCC"], "close": [129.0, 35.5, 12.9],
        "company_name": ["AAA Ltd", "BBB Ltd", "CCC Ltd"], "sector": ["Cement", "Banks", "Power"],
        "prob_5": [0.62, 0.41, 0.5], "rank_5": [1.0, 0.33, 0.67], "signal_5": ["BUY", "SELL", "HOLD"],
        "prob_lgbm_5": [0.60, 0.42, 0.5], "prob_dl_5": [0.64, 0.40, np.nan],
        "score_5": [100.0, 33.3, 66.7], "label_5": ["Strong Buy", "Sell", "Hold"],
        "source": "LightGBM + dl_lstm ensemble (test)",
    }).to_parquet(processed / "predictions_latest.parquet")
    (models / "lgbm_h5").mkdir(parents=True)
    (models / "lgbm_h5" / "meta.json").write_text(json.dumps({
        "trained_at": "2026-10-19T10:00:00", "train_start": "2014-04-01",
        "train_end": "2026-10-01", "train_rows": 1000,
    }))
    (models / "lgbm_h5" / "evaluation.json").write_text(json.dumps({
        "overall": {"auc": 0.55}, "folds": [{"test_year": 2025, "auc": 0.56}],
        "backtest_summary": {"strategy": {"cagr": 0.2}, "benchmark": {"cagr": None}},
        "equity_curve": [{"date": "2025-01-01", "strategy": 1.0, "benchmark": 1.0}],
        "feature_importance": [{"feature": "vol_60", "gain": 0.1}],
    }))

    store = DataStore(processed=processed, models=models)
    app.dependency_overrides[get_store] = lambda: store
    yield TestClient(app)
    app.dependency_overrides.clear()


def test_overview(client):
    r = client.get("/api/overview").json()
    assert r["top_gainer"]["symbol"] in {"AAA", "CCC"}
    assert r["top_loser"]["symbol"] == "BBB"
    assert r["most_active"]["symbol"] == "CCC"
    assert r["breadth"] == {"advancers": 2, "decliners": 1, "unchanged": 0}


def test_movers_and_index(client):
    m = client.get("/api/movers?limit=2").json()
    assert [q["symbol"] for q in m["losers"]][0] == "BBB"
    idx = client.get("/api/index/history?range=ALL").json()
    assert len(idx) == 30 and idx[-1]["value"] > idx[0]["value"]


def test_symbol_search(client):
    assert client.get("/api/symbols?q=bb").json()[0]["symbol"] == "BBB"


def test_stock_detail_and_history(client):
    s = client.get("/api/stocks/aaa").json()
    assert s["symbol"] == "AAA" and s["in_universe"]
    assert s["signals"] == [{"horizon": 5, "prob": 0.62, "rank": 1.0, "signal": "BUY",
                             "prob_lgbm": 0.60, "prob_dl": 0.64}]
    assert s["signal_source"].startswith("LightGBM + dl_lstm")
    assert s["technicals"]["dist_sma_200"] is None
    h = client.get("/api/stocks/AAA/history?range=ALL").json()
    assert len(h) == 30
    assert client.get("/api/stocks/NOPE").status_code == 404


def test_predictions_filter(client):
    r = client.get("/api/predictions?horizon=5&signal=BUY").json()
    assert [i["symbol"] for i in r["items"]] == ["AAA"]
    assert r["source"].startswith("LightGBM + dl_lstm")
    hold = client.get("/api/predictions?horizon=5&signal=HOLD").json()["items"][0]
    assert hold["prob_dl"] is None  # DL had no prediction for CCC -> null, not NaN
    assert client.get("/api/predictions?horizon=99").status_code == 404


def test_model_performance(client):
    r = client.get("/api/model/performance").json()
    assert r[0]["horizon"] == 5 and r[0]["overall"]["auc"] == 0.55
    assert r[0]["model"] == "lgbm" and r[0]["model_label"] == "Nova Model A"


def test_model_performance_lists_dl_runs_but_not_smoke(client):
    import shutil

    models = app.dependency_overrides[get_store]().models_dir
    for name in ["dl_lstm_h5", "dl_lstm_smoke_h5"]:
        shutil.copytree(models / "lgbm_h5", models / name)
    r = client.get("/api/model/performance").json()
    assert [(x["model"], x["horizon"]) for x in r] == [("lgbm", 5), ("dl_lstm", 5)]
    # Live signals still come from LightGBM only.
    assert app.dependency_overrides[get_store]().horizons() == [5]


def test_screener(client):
    r = client.get("/api/screener").json()
    rows = {i["symbol"]: i for i in r["items"]}
    assert set(rows) == {"AAA", "BBB", "CCC"}
    assert rows["AAA"]["ret_1w"] == pytest.approx(129.0 / 124.0 - 1)  # 5 sessions back
    assert rows["BBB"]["change_pct"] < 0
    assert rows["AAA"]["signal_5"] == "BUY"
    assert rows["AAA"]["dist_sma_200"] is None  # NaN -> null


def test_sectors(client):
    items = client.get("/api/sectors").json()["items"]
    banks = next(i for i in items if i["sector"] == "Banks")
    assert banks["stocks"] == 1 and banks["decliners"] == 1
    assert banks["best_symbol"] == "BBB"
    assert items[0]["sector"] == "Power"  # largest traded value first
    assert len(banks["trend"]) == 29 and banks["trend"][-1] < 100  # BBB falls every day
    assert banks["market_cap"] is None  # no share counts without the knowledge base
    assert banks["ret_6m"] is None  # not enough history in the fixture


def test_sector_market_cap():
    from psx_ai.api.analytics import sector_performance
    snap = pd.DataFrame({
        "symbol": ["A", "B"], "sector": ["X", "X"], "close": [10.0, 20.0], "traded_value_20": [1.0, 1.0],
        "change_pct": [0.01, -0.02], "traded_value": [5.0, 5.0],
        **{c: [0.1, 0.2] for c in ["ret_1w", "ret_1m", "ret_3m", "ret_6m", "ret_1y", "ret_ytd"]},
    })
    row = sector_performance(snap, {"A": 100, "B": None}).iloc[0]
    assert row["market_cap"] == 1000.0  # only members with a known share count
    assert row["ret_1y"] == pytest.approx(0.15)


@pytest.fixture
def chat(client, monkeypatch):
    from psx_ai.chat import assistant, retrieval
    monkeypatch.setattr(retrieval, "_index", lambda: [{"symbol": s, "company_name": f"{s} Ltd"} for s in ["AAA", "BBB", "CCC"]])
    monkeypatch.setattr(assistant.llm, "available_models", lambda: [])  # no local LLM in tests
    return lambda q: client.post("/api/chat", json={"message": q}).json()


def test_chat_top_picks(chat):
    r = chat("Top stocks to buy this week")
    assert r["source"] == "data" and r["disclaimer"]
    table = r["blocks"][0]
    assert [row["symbol"] for row in table["rows"]] == ["AAA"]
    assert table["rows"][0]["signal"] == "Strong Buy"


def test_chat_roman_urdu_and_fallback_horizon(chat):
    r = chat("Agle saal ke liye konsa share lun?")
    assert "abhi train nahi hua" in r["reply"]  # no 252-session model in the fixture
    assert r["blocks"][0]["rows"][0]["symbol"] == "AAA"


def test_chat_avoid_symbol_and_sector(chat):
    assert chat("Kin shares se bachna chahiye?")["blocks"][0]["rows"][0]["symbol"] == "BBB"
    r = chat("BBB ka kya haal hai?")
    assert r["blocks"][0]["rows"][0]["symbol"] == "BBB" and "**BBB**" in r["reply"]
    assert chat("cement sector kaisa hai")["blocks"][0]["title"] == "Cement"


def test_chat_help_and_unknown(chat):
    assert chat("hello")["source"] == "help"
    assert chat("what is the weather")["source"] == "help"


def test_breadth(client):
    b = client.get("/api/market/breadth?range=ALL").json()
    assert len(b) == 30
    assert b[-1]["advancers"] == 2 and b[-1]["decliners"] == 1
    assert b[-1]["index"] is not None


def test_market_status_hours():
    assert market_status(datetime(2026, 10, 19, 10, 0, tzinfo=PKT)).is_open  # Monday
    assert not market_status(datetime(2026, 10, 18, 10, 0, tzinfo=PKT)).is_open  # Sunday
    assert not market_status(datetime(2026, 10, 19, 16, 0, tzinfo=PKT)).is_open


def test_port_guard(monkeypatch):
    import socket

    from psx_ai.api.main import DEFAULT_PORT, api_port, port_in_use

    monkeypatch.delenv("PSX_API_PORT", raising=False)
    assert api_port() == DEFAULT_PORT != 8000  # 8000 is reserved for the HRMS project
    monkeypatch.setenv("PSX_API_PORT", "8020")
    assert api_port() == 8020

    with socket.socket() as srv:
        srv.bind(("127.0.0.1", 0))
        srv.listen()
        busy = srv.getsockname()[1]
        assert port_in_use("127.0.0.1", busy)
    assert not port_in_use("127.0.0.1", busy)


def test_news_and_announcements_empty_without_data(client):
    r = client.get("/api/news").json()
    assert r["items"] == [] and "lexicon" in r["sentiment_method"]
    assert client.get("/api/announcements").json() == []


def test_predictions_list_horizons(client):
    assert client.get("/api/predictions?horizon=5").json()["horizons"] == [5]


def _dividend_inputs():
    snapshot = pd.DataFrame({
        "symbol": ["AAA", "BBB", "ETF", "PRF", "OLD"],
        "company_name": ["AAA Ltd", "BBB Ltd", "Some ETF", "AAA Ltd (PR)", "Old Ltd"],
        "sector": ["Cement", "Banks", "Exchange Traded Funds", "Cement", "Banks"],
        "close": [100.0, 40.0, 10.0, 20.0, 50.0], "traded_value_20": [1e6] * 5,
        "change_pct": [0.01] * 5, "ret_1y": [0.1] * 5,
    })
    as_of = pd.Timestamp("2026-10-01")

    def action(symbol, day, prev, ldcp, dividend=True, bonus=False, right=False, event="marked"):
        return {"symbol": symbol, "date": pd.Timestamp(day), "prev_close": prev, "ldcp": ldcp, "adj_ratio": ldcp / prev,
                "adj_event": event, "ex_dividend": dividend, "ex_bonus": bonus, "ex_right": right}

    actions = pd.DataFrame([
        action("AAA", "2026-03-01", 105.0, 100.0),            # Rs 5
        action("AAA", "2026-08-01", 104.0, 100.0),            # Rs 4
        action("AAA", "2023-03-01", 100.0, 95.0),             # older year, only in the 5-year record
        action("BBB", "2026-05-01", 410.0, 400.0),            # Rs 10 before a 10-for-1 split...
        action("BBB", "2026-06-01", 400.0, 40.0, dividend=False, event="unmarked"),  # ...is Rs 1 today
        action("ETF", "2026-05-01", 11.0, 10.0),              # not a company
        action("PRF", "2026-05-01", 21.0, 20.0),              # preference share
        action("OLD", "2024-05-01", 55.0, 50.0),              # nothing in the last 12 months
    ])
    predictions = pd.DataFrame({"symbol": ["AAA"], "score_5": [91.0], "label_5": ["Strong Buy"]})
    return snapshot, actions, predictions, as_of


def test_dividend_table():
    from psx_ai.api.analytics import dividend_table
    snapshot, actions, predictions, as_of = _dividend_inputs()
    d = dividend_table(snapshot, actions, predictions, as_of, {"AAA": 1000}).set_index("symbol")
    assert list(d.index) == ["AAA", "BBB"]  # top yield first; funds, preference shares, lapsed payers out
    a, b = d.loc["AAA"], d.loc["BBB"]
    assert a["dps_ttm"] == pytest.approx(9.0) and a["payments_ttm"] == 2
    assert a["yield_ttm"] == pytest.approx(0.09) and a["years_paid_5y"] == 2
    assert a["market_cap"] == 100_000 and a["last_dps"] == pytest.approx(4.0)
    assert a["signals"] == {"5": {"score": 91.0, "label": "Strong Buy"}}
    assert b["dps_ttm"] == pytest.approx(1.0) and b["yield_ttm"] == pytest.approx(0.025)  # restated for the split
    assert b["signals"] == {} and pd.isna(b["market_cap"])


def test_dividends_endpoint_empty_without_actions(client):
    r = client.get("/api/dividends").json()
    assert r["items"] == [] and r["horizons"] == [5]


def test_model_live_404_until_built_then_served(client):
    assert client.get("/api/model/live").status_code == 404
    store = app.dependency_overrides[get_store]()
    (store._live.path).write_text(json.dumps({
        "generated": "2026-11-11T07:00:00", "rules": {"late_days": 3, "min_sessions": 60},
        "horizons": [{"horizon": 5, "saved_sessions": 11, "matured_sessions": 6, "min_sessions": 60,
                      "status": "too_early", "backtest_auc": 0.56, "auc": 0.57}],
        "daily": {"5": []}, "missing_sessions": ["2026-10-21"], "late_sessions": [],
        "freshness": [{"source": "news", "label": "Business news", "latest": "2026-11-10", "age_days": 1,
                       "limit_days": 3, "ok": True}],
    }))
    r = client.get("/api/model/live").json()
    assert r["horizons"][0]["status"] == "too_early" and r["missing_sessions"] == ["2026-10-21"]


def test_stock_health_404_without_sbp_data(client):
    assert client.get("/api/stocks/AAA/health").status_code == 404


def test_stock_health_from_sbp_items(client):
    store = app.dependency_overrides[get_store]()
    rows = []
    for sym, pat in [("AAA", 30.0), ("BBB", -5.0), ("CCC", 10.0)]:
        for y in (2024, 2025):
            rows.append({"symbol": sym, "year": y, "period_end": pd.Timestamp(f"{y}-06-30"), "sales": 100.0, "pat": pat,
                         "equity": 200.0, "gross_profit": 40.0, "current_liab": 100.0, "noncurrent_liab": 50.0,
                         "total_assets": 400.0, "ebit": 30.0, "fin_expense": 10.0, "current_assets": 120.0,
                         "cfo": 10.0, "cash_dividends": 0.0})
    pd.DataFrame(rows).to_parquet(store._sbp.path)
    r = client.get("/api/stocks/bbb/health").json()
    assert r["kind"] == "company" and r["fiscal_year"] == 2025 and r["source"].startswith("State Bank")
    roe = next(m for m in r["measures"] if m["key"] == "roe")
    assert roe["status"] == "Weak" and roe["peers"] == "all"  # loss-making; sector too small
