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
    assert r[0]["model"] == "lgbm" and r[0]["model_label"] == "LightGBM"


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
