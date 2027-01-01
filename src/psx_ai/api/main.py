"""FastAPI service for the PSX AI dashboard.

Run::

    psx-api                      # http://127.0.0.1:8010, docs at /docs (port: PSX_API_PORT)
"""

from __future__ import annotations

import math
import os
import socket
from datetime import datetime, time, timedelta, timezone
from typing import Literal

import numpy as np
import pandas as pd
from fastapi import Depends, FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware

from psx_ai import __version__
from psx_ai.api import health as company_health_lib
from psx_ai.api import schemas
from psx_ai.api import stock_profile as sp
from psx_ai.api import trading
from psx_ai.api.store import DataStore
from psx_ai.chat.assistant import Assistant
from psx_ai.config import data_path
from psx_ai.data.indices import MAIN_INDICES

app = FastAPI(title="PSX AI API", version=__version__)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)

_store = DataStore()
Range = Literal["1M", "3M", "6M", "1Y", "5Y", "ALL"]
RANGE_OFFSETS = {
    "1M": pd.DateOffset(months=1), "3M": pd.DateOffset(months=3), "6M": pd.DateOffset(months=6),
    "1Y": pd.DateOffset(years=1), "5Y": pd.DateOffset(years=5),
}
# Movers ignore near-untraded stocks, like most market summaries do.
MIN_MOVER_VOLUME = 10_000
PKT = timezone(timedelta(hours=5))
INDEX_NAME = "Liquid-150 Index"
INDEX_DESCRIPTION = (
    "Equal-weighted index of the 150 most liquid PSX stocks, base 1000 in 2014. "
    "Used until KSE-100 data is added."
)


def get_store() -> DataStore:
    return _store


def _num(v) -> float | None:
    if v is None or (isinstance(v, float) and math.isnan(v)) or v is pd.NA:
        return None
    return float(v)


def _since(dates: pd.Series, range_: Range) -> pd.Series:
    if range_ == "ALL":
        return pd.Series(True, index=dates.index)
    return dates >= dates.max() - RANGE_OFFSETS[range_]


def _quote(row: pd.Series) -> schemas.Quote:
    close, ldcp = _num(row["close"]), _num(row["ldcp"])
    change = close - ldcp if close is not None and ldcp else None
    return schemas.Quote(
        symbol=row["symbol"], company_name=row["company_name"], date=row["date"].date(),
        open=_num(row["open"]), high=_num(row["high"]), low=_num(row["low"]),
        close=close, ldcp=ldcp, change=change,
        change_pct=change / ldcp if change is not None else None,
        volume=int(row["volume"]), value=close * int(row["volume"]) if close is not None else None,
    )


def _latest_session(store: DataStore) -> pd.DataFrame:
    eod = store.eod
    day = eod[eod["date"] == eod["date"].max()].copy()
    day["change_pct"] = day["close"] / day["ldcp"] - 1
    return day


def market_status(now: datetime | None = None) -> schemas.MarketStatus:
    """Approximate regular session (Mon-Fri 09:30-15:30 PKT). Holidays are not known."""
    now = (now or datetime.now(PKT)).astimezone(PKT)
    is_open = now.weekday() < 5 and time(9, 30) <= now.time() < time(15, 30)
    return schemas.MarketStatus(
        is_open=is_open,
        label="Open" if is_open else "Closed",
        note="Closes 3:30 PM PKT" if is_open else "Opens 9:30 AM PKT (Mon-Fri)",
    )


@app.get("/api/health")
def health() -> dict:
    return {"status": "ok", "version": __version__}


@app.get("/api/overview", response_model=schemas.Overview)
def overview(store: DataStore = Depends(get_store)):
    day = _latest_session(store)
    movers = day[day["traded"] & (day["volume"] >= MIN_MOVER_VOLUME)].dropna(subset=["change_pct"])
    index = store.market_index["value"]
    traded = day[day["traded"]].dropna(subset=["change_pct"])
    return schemas.Overview(
        as_of=day["date"].iloc[0].date(),
        market_status=market_status(),
        index=schemas.IndexSnapshot(
            name=INDEX_NAME, description=INDEX_DESCRIPTION,
            value=float(index.iloc[-1]),
            change=float(index.iloc[-1] - index.iloc[-2]),
            change_pct=float(index.iloc[-1] / index.iloc[-2] - 1),
        ),
        top_gainer=_quote(movers.loc[movers["change_pct"].idxmax()]) if len(movers) else None,
        top_loser=_quote(movers.loc[movers["change_pct"].idxmin()]) if len(movers) else None,
        most_active=_quote(day.loc[day["volume"].idxmax()]) if len(day) else None,
        breadth=schemas.Breadth(
            advancers=int((traded["change_pct"] > 0).sum()),
            decliners=int((traded["change_pct"] < 0).sum()),
            unchanged=int((traded["change_pct"] == 0).sum()),
        ),
    )


@app.get("/api/movers", response_model=schemas.Movers)
def movers(limit: int = Query(5, ge=1, le=50), store: DataStore = Depends(get_store)):
    day = _latest_session(store)
    liquid = day[day["traded"] & (day["volume"] >= MIN_MOVER_VOLUME)].dropna(subset=["change_pct"])
    return schemas.Movers(
        as_of=day["date"].iloc[0].date(),
        gainers=[_quote(r) for _, r in liquid.nlargest(limit, "change_pct").iterrows()],
        losers=[_quote(r) for _, r in liquid.nsmallest(limit, "change_pct").iterrows()],
        active=[_quote(r) for _, r in day.nlargest(limit, "volume").iterrows()],
        value=[_quote(r) for _, r in day.assign(_v=day["close"] * day["volume"]).nlargest(limit, "_v").iterrows()],
    )


@app.get("/api/index/history", response_model=list[schemas.SeriesPoint])
def index_history(range: Range = "1Y", store: DataStore = Depends(get_store)):
    idx = store.market_index.reset_index()
    idx = idx[_since(idx["date"], range)]
    return [schemas.SeriesPoint(date=d.date(), value=v) for d, v in zip(idx["date"], idx["value"])]


@app.get("/api/symbols", response_model=list[schemas.SymbolInfo])
def symbols(
    q: str = "", active_only: bool = True, limit: int = Query(20, ge=1, le=2000),
    store: DataStore = Depends(get_store),
):
    s = store.symbols
    if active_only:
        s = s[s["is_active"]]
    if q:
        qu = q.strip().upper()
        match = s["symbol"].str.startswith(qu) | s["company_name"].str.upper().str.contains(qu, regex=False)
        s = s[match].assign(_exact=s["symbol"].eq(qu), _prefix=s["symbol"].str.startswith(qu))
        s = s.sort_values(["_exact", "_prefix", "avg_volume"], ascending=False)
    else:
        s = s.sort_values("avg_volume", ascending=False)
    return [
        schemas.SymbolInfo(symbol=r.symbol, company_name=r.company_name, sector=r.sector,
                           is_active=bool(r.is_active))
        for r in s.head(limit).itertuples()
    ]


def _symbol_rows(store: DataStore, symbol: str) -> pd.DataFrame:
    rows = store.eod[store.eod["symbol"] == symbol.upper()]
    if rows.empty:
        raise HTTPException(404, f"Unknown symbol {symbol}")
    return rows


@app.get("/api/stocks/{symbol}", response_model=schemas.StockDetail)
def stock(symbol: str, store: DataStore = Depends(get_store)):
    rows = _symbol_rows(store, symbol)
    sym = rows["symbol"].iloc[0]
    info = store.symbols.set_index("symbol").loc[sym]
    last_year = rows[rows["date"] >= rows["date"].max() - pd.DateOffset(years=1)]

    technicals, in_universe = None, False
    if sym in store.latest_features.index:
        f = store.latest_features.loc[sym]
        in_universe = bool(f["in_universe"])
        technicals = schemas.Technicals(
            rsi_14=_num(f["rsi_14"]), dist_sma_50=_num(f["dist_sma_50"]),
            dist_sma_200=_num(f["dist_sma_200"]), pos_52w=_num(f["pos_52w"]),
            volatility_20=_num(f["vol_20"]), ret_5=_num(f["ret_5"]), ret_20=_num(f["ret_20"]),
        )

    signals, signal_source = [], None
    preds = store.predictions.set_index("symbol")
    if sym in preds.index:
        p = preds.loc[sym]
        signal_source = p.get("source")
        for h in store.horizons():
            if f"prob_{h}" in p:
                signals.append(schemas.Signal(
                    horizon=h, prob=p[f"prob_{h}"], rank=p[f"rank_{h}"], signal=p[f"signal_{h}"],
                    prob_lgbm=_num(p.get(f"prob_lgbm_{h}")), prob_dl=_num(p.get(f"prob_dl_{h}")),
                ))

    return schemas.StockDetail(
        symbol=sym, company_name=info["company_name"], sector=info["sector"],
        is_active=bool(info["is_active"]), in_universe=in_universe,
        quote=_quote(rows.iloc[-1]),
        # Raw (quoted) prices, matching what the market showed at the time.
        high_52w=_num(last_year["high"].max()), low_52w=_num(last_year["low"].min()),
        avg_volume_20=_num(rows["volume"].tail(20).mean()),
        technicals=technicals, signals=signals, signal_source=signal_source,
    )


@app.get("/api/stocks/{symbol}/history", response_model=list[schemas.Candle])
def stock_history(
    symbol: str, range: Range = "1Y", adjusted: bool = True, store: DataStore = Depends(get_store)
):
    """Daily candles. `adjusted=true` removes dividend/bonus/split jumps (best for charts)."""
    rows = _symbol_rows(store, symbol)
    rows = rows[_since(rows["date"], range) & rows["close"].notna()]
    p = "adj_" if adjusted else ""
    return [
        schemas.Candle(date=r["date"].date(), open=_num(r[f"{p}open"]), high=_num(r[f"{p}high"]),
                       low=_num(r[f"{p}low"]), close=float(r[f"{p}close"]), volume=int(r["volume"]))
        for _, r in rows.iterrows()
    ]


def _badge(badges: pd.DataFrame, symbol: str) -> dict:
    """Company health badge (SBP data, not a prediction) shown next to the AI signal."""
    if symbol not in badges.index:
        return {"health": None, "health_year": None}
    b = badges.loc[symbol]
    return {"health": b["health"] if pd.notna(b["health"]) else None, "health_year": int(b["health_year"])}


@app.get("/api/predictions", response_model=schemas.PredictionList)
def predictions(
    horizon: int = 5,
    signal: Literal["BUY", "HOLD", "SELL"] | None = None,
    sector: str | None = None,
    limit: int = Query(150, ge=1, le=500),
    store: DataStore = Depends(get_store),
):
    p = store.predictions
    if f"prob_{horizon}" not in p:
        raise HTTPException(404, f"No model for horizon {horizon}")
    if signal:
        p = p[p[f"signal_{horizon}"] == signal]
    if sector:
        p = p[p["sector"] == sector]
    p = p.sort_values(f"prob_{horizon}", ascending=False).head(limit)
    all_preds = store.predictions
    changes = store.snapshot.set_index("symbol")["change_pct"]
    volumes = store.snapshot.set_index("symbol")["volume"]
    badges = store.health_badges
    return schemas.PredictionList(
        as_of=all_preds["date"].max().date(),
        horizon=horizon,
        source=all_preds["source"].iloc[0] if "source" in all_preds and len(all_preds) else None,
        horizons=sorted(int(c[5:]) for c in all_preds.columns if c.startswith("prob_") and c[5:].isdigit()),
        items=[
            schemas.Prediction(
                symbol=r["symbol"], company_name=r["company_name"], sector=r["sector"],
                close=r["close"], prob=r[f"prob_{horizon}"], rank=r[f"rank_{horizon}"],
                signal=r[f"signal_{horizon}"],
                prob_lgbm=_num(r.get(f"prob_lgbm_{horizon}")), prob_dl=_num(r.get(f"prob_dl_{horizon}")),
                change_pct=_num(changes.get(r["symbol"])),
                score=_num(r.get(f"score_{horizon}")), label=r.get(f"label_{horizon}"),
                exp_return_5=_num(r.get("exp_return_5")), exp_hit_5=_num(r.get("exp_hit_5")),
                target_5=_num(r.get("target_5")),
                exp_return_20=_num(r.get("exp_return_20")), exp_hit_20=_num(r.get("exp_hit_20")),
                target_20=_num(r.get("target_20")),
                exp_return=_num(r.get(f"exp_return_{horizon}")), exp_hit=_num(r.get(f"exp_hit_{horizon}")),
                target=_num(r.get(f"target_{horizon}")),
                volume=int(volumes[r["symbol"]]) if r["symbol"] in volumes.index and pd.notna(volumes[r["symbol"]]) else None,
                **_badge(badges, r["symbol"]),
            )
            for _, r in p.iterrows()
        ],
    )


INDEX_NOTE = (
    "Official PSX values from {first} onward. Earlier values are an approximate reconstruction "
    "from today's constituents and free floats (typically within ~5-15% of the official level)."
)


@app.get("/api/indices", response_model=list[schemas.IndexCard])
def indices(store: DataStore = Depends(get_store)):
    """Official KSE-100, KSE-30, KMI-30 and All Share values with a 30-session sparkline."""
    off, hist = store.indices_official, store.indices_history
    out = []
    for code, name in MAIN_INDICES.items():
        o = off[off["index"] == code].sort_values("date")
        if o.empty:
            continue
        last = o.iloc[-1]
        spark = hist[hist["index"] == code].sort_values("date")["value"].tail(30).round(2).tolist()
        out.append(schemas.IndexCard(
            code=code, name=name, as_of=last["date"].date(), value=last["current"], change=last["change"],
            change_pct=last["change_pct"] / 100, high=_num(last["high"]), low=_num(last["low"]),
            prev_close=_num(last["ldcp"]), spark=spark,
        ))
    return out


@app.get("/api/indices/{code}/history", response_model=schemas.IndexHistory)
def index_history_official(code: str, range: Range = "1Y", store: DataStore = Depends(get_store)):
    code = code.upper()
    h = store.indices_history
    h = h[h["index"] == code]
    if h.empty:
        raise HTTPException(404, f"Unknown index {code}")
    first_official = h.loc[h["official"], "date"].min()
    h = h[_since(h["date"], range)]
    return schemas.IndexHistory(
        code=code, name=MAIN_INDICES.get(code, code),
        note=INDEX_NOTE.format(first=first_official.date() if pd.notna(first_official) else "n/a"),
        points=[schemas.IndexPoint(date=d.date(), value=v, official=o)
                for d, v, o in zip(h["date"], h["value"], h["official"])],
    )


@app.get("/api/market/summary", response_model=schemas.MarketSummary)
def market_summary(store: DataStore = Depends(get_store)):
    """Market cap, volume, value and turnover for the latest session vs the previous one."""
    eod = store.eod
    sessions = np.sort(eod["date"].unique())
    shares = {s: c.get("equity", {}).get("shares") for s, c in store.companies.items()}

    def session_stats(d):
        day = eod[(eod["date"] == d) & eod["traded"]]
        cap_rows = eod[(eod["date"] == d) & eod["symbol"].isin(shares) & eod["close"].notna()]
        cap = float((cap_rows["close"] * cap_rows["symbol"].map(shares).astype(float)).sum())
        value = float((day["close"] * day["volume"]).sum())
        return {"market_cap": cap, "volume": float(day["volume"].sum()), "traded_value": value,
                "turnover_pct": value / cap * 100 if cap else None, "companies_traded": float(len(day))}

    now, prev = session_stats(sessions[-1]), session_stats(sessions[-2])
    stat = lambda k: schemas.StatChange(
        value=now[k], change_pct=(now[k] / prev[k] - 1) if now[k] and prev[k] else None)
    b = overview(store).breadth
    return schemas.MarketSummary(
        as_of=pd.Timestamp(sessions[-1]).date(),
        market_cap=stat("market_cap"), volume=stat("volume"), traded_value=stat("traded_value"),
        turnover_pct=stat("turnover_pct"), companies_traded=stat("companies_traded"),
        advancers=b.advancers, decliners=b.decliners, unchanged=b.unchanged,
        market_cap_coverage=f"{len(shares)} companies with share counts from PSX company pages",
    )


@app.get("/api/stocks/{symbol}/profile", response_model=schemas.StockProfile)
def stock_profile(symbol: str, store: DataStore = Depends(get_store)):
    rows = _symbol_rows(store, symbol)
    sym = rows["symbol"].iloc[0]
    last = rows.iloc[-1]
    close = float(last["close"])
    company = store.companies.get(sym)
    snapshot = store.snapshot
    market = snapshot.set_index("symbol").loc[sym] if sym in set(snapshot["symbol"]) else None
    preds = store.predictions.set_index("symbol")
    pred = preds.loc[sym] if sym in preds.index else None

    actions = pd.read_parquet(data_path("processed") / "corporate_actions.parquet")
    actions = actions[actions["symbol"] == sym]
    dy, dps = sp.dividend_yield(actions, close, last["date"].date())
    eps, eps_period = sp.latest_eps(company)
    pe = sp.pe_ratio(close, company)
    sector = market["sector"] if market is not None else None
    s_pe = sp.sector_pe(snapshot, sector, store.companies) if sector else None
    year = rows[rows["date"] >= rows["date"].max() - pd.DateOffset(years=1)]
    eq = (company or {}).get("equity", {})
    ratios = (company or {}).get("ratios") or {}
    latest_ratios = next(iter(ratios.values()), {}) if ratios else {}
    kse = store.indices_history
    kse = kse[kse["index"] == "KSE100"].set_index("date")["value"]

    peers = []
    if sector:
        group = snapshot[snapshot["sector"] == sector].sort_values("traded_value_20", ascending=False).head(8)
        if sym not in set(group["symbol"]) and market is not None:
            group = pd.concat([group.head(7), snapshot[snapshot["symbol"] == sym]])
        for r in group.itertuples():
            c = store.companies.get(r.symbol, {})
            peers.append(schemas.Peer(
                symbol=r.symbol, company_name=r.company_name, close=r.close, change_pct=_num(r.change_pct),
                ret_1m=_num(r.ret_1m), ret_1y=_num(r.ret_1y), pe=sp.pe_ratio(r.close, c),
                market_cap=(c.get("equity", {}).get("shares") or 0) * r.close or None,
                signal_5=getattr(r, "signal_5", None) if isinstance(getattr(r, "signal_5", None), str) else None,
                is_self=r.symbol == sym,
            ))

    return schemas.StockProfile(
        symbol=sym, as_of=last["date"].date(),
        day_low=_num(last["low"]), day_high=_num(last["high"]),
        low_52w=_num(year["low"].min()), high_52w=_num(year["high"].max()),
        eps=eps, eps_period=eps_period, pe=pe, sector_pe=s_pe, dividend_yield=dy, dividend_ttm=dps or None,
        market_cap=(eq.get("shares") or 0) * close or None, shares=eq.get("shares"),
        free_float_pct=eq.get("free_float_pct"), beta=sp.beta(rows, kse),
        net_margin_pct=_num(latest_ratios.get("Net Profit Margin (%)")),
        eps_growth_pct=_num(latest_ratios.get("EPS Growth (%)")),
        performance=sp.performance(rows),
        risk=sp.risk_levels(close, _num(market["vol_20"]) if market is not None else None, sp.atr(rows)),
        reasoning=sp.reasoning(market, pred, pe, s_pe, dy),
        corporate_actions=sp.corporate_actions(actions),
        peers=peers, company=company,
    )


@app.get("/api/stocks/{symbol}/fundamentals", response_model=schemas.Fundamentals)
def stock_fundamentals(symbol: str, store: DataStore = Depends(get_store)):
    """Ratios vs sector medians, 4-year financials, and returns vs sector and KSE-100."""
    rows = _symbol_rows(store, symbol)
    sym, last = rows["symbol"].iloc[0], rows.iloc[-1]
    close, as_of = float(last["close"]), last["date"].date()
    snapshot = store.snapshot.set_index("symbol")
    sector = snapshot.loc[sym, "sector"] if sym in snapshot.index else None
    company = store.companies.get(sym)
    actions = pd.read_parquet(data_path("processed") / "corporate_actions.parquet")
    by_symbol = dict(tuple(actions.groupby("symbol")))
    empty = actions.iloc[0:0]

    def ratios_for(s: str, c: float) -> dict:
        dy, _ = sp.dividend_yield(by_symbol.get(s, empty), c, as_of)
        return sp.company_ratios(c, store.companies.get(s), dy)

    mine = ratios_for(sym, close)
    members = snapshot[snapshot["sector"] == sector] if sector else snapshot.iloc[0:0]
    member_ratios = [ratios_for(s, r.close) for s, r in members.iterrows() if s in store.companies]
    medians = {}
    for key, *_ in sp.RATIO_CARDS:
        vals = [r[key] for r in member_ratios if r[key] is not None and (key != "pe" or r[key] < 200)]
        medians[key] = float(np.median(vals)) if len(vals) >= 3 else None
    cards = [
        schemas.RatioCard(key=k, label=label, unit=unit, better=better, value=mine[k], sector_median=medians[k],
                          tag=sp.ratio_tag(k, mine[k], medians[k]))
        for k, label, unit, better in sp.RATIO_CARDS
    ]

    annual = sp.annual_series(company)
    rev, rev_yoy = sp.yoy(annual, "revenue")
    np_, np_yoy = sp.yoy(annual, "net_profit")
    eps, eps_yoy = sp.yoy(annual, "eps")
    eq = (company or {}).get("equity", {})
    _, dps = sp.dividend_yield(by_symbol.get(sym, empty), close, as_of)
    latest_fy = annual[-1]["period"] if annual else None
    highlights = [
        {"label": annual[-1]["revenue_label"] if annual else "Revenue", "value": rev, "unit": "pkr_thousands", "yoy": rev_yoy, "period": latest_fy},
        {"label": "Net Profit", "value": np_, "unit": "pkr_thousands", "yoy": np_yoy, "period": latest_fy},
        {"label": "EPS", "value": eps, "unit": "pkr", "yoy": eps_yoy, "period": latest_fy},
        {"label": "Market Cap", "value": (eq.get("shares") or 0) * close or None, "unit": "pkr", "yoy": None, "period": str(as_of)},
        {"label": "Dividend / Share (12m)", "value": dps or None, "unit": "pkr", "yoy": None, "period": "estimated"},
        {"label": "P/E Ratio", "value": mine["pe"], "unit": "x", "yoy": None, "period": f"sector {medians['pe']:.1f}" if medians["pe"] else None},
    ]

    quarterly_raw = (company or {}).get("financials", {}).get("quarterly") or {}
    qkey = lambda p: (sp._year_key(p), p)
    quarterly = []
    for p in sorted(quarterly_raw, key=qkey):
        label, r = sp.revenue_of(quarterly_raw[p])
        quarterly.append({"period": p, "revenue": r, "revenue_label": label,
                          "net_profit": _num(quarterly_raw[p].get("Profit after Taxation")), "eps": _num(quarterly_raw[p].get("EPS"))})
    ratio_hist = (company or {}).get("ratios") or {}
    ratio_history = [{"period": p, **{k: _num(v) for k, v in ratio_hist[p].items()}} for p in sorted(ratio_hist, key=sp._year_key)]

    perf = sp.performance(rows)
    kse = store.indices_history
    kse = kse[kse["index"] == "KSE100"].set_index("date")["value"]
    kse_rows = pd.DataFrame({"date": kse.index, "adj_close": kse.to_numpy()})
    kse_perf = sp.performance(kse_rows) if len(kse_rows) else {}
    sector_cols = {"1W": "ret_1w", "1M": "ret_1m", "3M": "ret_3m", "6M": "ret_6m", "1Y": "ret_1y", "YTD": "ret_ytd"}
    performance = [
        {"period": p, "stock": perf.get(p), "kse100": _num(kse_perf.get(p)),
         "sector": _num(members[col].median()) if len(members) and col in members else None}
        for p, col in sector_cols.items()
    ]

    return schemas.Fundamentals(
        symbol=sym, company_name=snapshot.loc[sym, "company_name"] if sym in snapshot.index else None, sector=sector,
        close=close, as_of=as_of, profile_fetched_on=(company or {}).get("fetched_on"), sector_size=len(member_ratios),
        ratios=cards, highlights=highlights, annual=annual, quarterly=quarterly, ratio_history=ratio_history,
        performance=performance,
        equity={"shares": eq.get("shares"), "free_float_shares": eq.get("free_float_shares"),
                "free_float_pct": eq.get("free_float_pct"), "market_cap": (eq.get("shares") or 0) * close or None},
        announcements=(company or {}).get("announcements", []),
    )


@app.get("/api/trading/setup/{symbol}", response_model=schemas.TradeSetup)
def trading_setup(symbol: str, store: DataStore = Depends(get_store)):
    """Next-session setup: pivots, ATR risk levels and the next-session model signal."""
    rows = _symbol_rows(store, symbol)
    sym = rows["symbol"].iloc[0]
    preds = store.predictions.set_index("symbol")
    out = trading.setup_for(rows, preds.loc[sym] if sym in preds.index else None)
    return schemas.TradeSetup(symbol=sym, company_name=rows["company_name"].iloc[-1], **out)


def _records(df: pd.DataFrame) -> list[dict]:
    """DataFrame rows as dicts with NaN -> None (JSON null)."""
    return df.astype(object).where(df.notna(), None).to_dict(orient="records")


@app.get("/api/screener", response_model=schemas.Screener)
def screener(store: DataStore = Depends(get_store)):
    """Every active stock with returns, liquidity, technicals and AI signals (filtered client-side)."""
    return schemas.Screener(as_of=store.eod["date"].max().date(), items=_records(store.snapshot))


@app.get("/api/sectors", response_model=schemas.Sectors)
def sectors(store: DataStore = Depends(get_store)):
    return schemas.Sectors(as_of=store.eod["date"].max().date(), items=_records(store.sectors))


@app.get("/api/market/breadth", response_model=list[schemas.BreadthPoint])
def market_breadth(range: Range = "6M", store: DataStore = Depends(get_store)):
    b = store.breadth.merge(
        store.market_index["value"].rename("index"), left_on="date", right_index=True, how="left"
    )
    b = b[_since(b["date"], range)]
    return [schemas.BreadthPoint(**r) for r in _records(b)]


MODEL_LABELS = {
    "ensemble": "Nova AI (live)",  # average of Model A and Model B
    "lgbm": "Nova Model A",
    "dl_lstm": "Nova Model B",
    "dl_transformer": "Nova Model C",
}


HEALTH_SOURCES = {
    "company": "State Bank of Pakistan, Financial Statements Analysis of Companies (Non-Financial) Listed at PSX",
    "bank": "State Bank of Pakistan, Financial Statements Analysis of Financial Sector (banks)",
}


@app.get("/api/stocks/{symbol}/health", response_model=schemas.CompanyHealth)
def stock_health(symbol: str, store: DataStore = Depends(get_store)):
    """Profitability, debt, liquidity, cash flow, growth and dividends vs sector peers (SBP data)."""
    sym = symbol.upper()
    for kind in ("bank", "company"):
        table = store.health_table(kind)
        if table is None:
            continue
        ranked, specs, cfg = table
        result = company_health_lib.company_health(sym, ranked, specs, cfg, kind, store.eod["date"].max())
        if result:
            return schemas.CompanyHealth(**result, source=HEALTH_SOURCES[kind])
    raise HTTPException(404, f"No State Bank financial data for {sym}")


@app.get("/api/dividends", response_model=schemas.Dividends)
def dividends(store: DataStore = Depends(get_store)):
    """Companies that paid cash dividends in the last 12 months, with their AI signals."""
    cols = store.predictions.columns
    return schemas.Dividends(
        as_of=store.eod["date"].max().date(),
        horizons=sorted(int(c[6:]) for c in cols if c.startswith("score_") and c[6:].isdigit()),
        items=_records(store.dividends),
    )


@app.get("/api/news", response_model=schemas.NewsList)
def news(
    category: str | None = None,
    symbol: str | None = None,
    sector: str | None = None,
    limit: int = Query(50, ge=1, le=300),
    store: DataStore = Depends(get_store),
):
    """Business news from free RSS feeds (Dawn, Business Recorder), tagged by keyword rules."""
    n = store.news
    if category:
        n = n[n["tags"].map(lambda t: category in list(t))]
    if symbol:
        n = n[n["symbols"].map(lambda s: symbol.upper() in list(s))]
    if sector:
        n = n[n["sector"] == sector]
    items = [
        {**r, "tags": list(r["tags"]), "symbols": list(r["symbols"]), "image": r["image"] or None,
         "sector": r["sector"] if isinstance(r["sector"], str) else None, "sentiment_score": int(r["sentiment_score"])}
        for r in n.head(limit).to_dict(orient="records")
    ]
    return schemas.NewsList(items=items, sentiment_method="Word-list (lexicon) score of the headline and summary; not a trained model yet.")


@app.get("/api/announcements", response_model=list[schemas.Announcement])
def announcements(
    symbols: str | None = Query(None, description="Comma-separated symbols; all companies if omitted"),
    category: str | None = None,
    limit: int = Query(30, ge=1, le=300),
    store: DataStore = Depends(get_store),
):
    """Latest PSX company announcements (filings with PDF links) from the knowledge base."""
    wanted = {s.strip().upper() for s in symbols.split(",")} if symbols else None
    rows = []
    for sym, company in store.companies.items():
        if wanted and sym not in wanted:
            continue
        name = (company.get("profile") or {}).get("name") or None
        for a in company.get("announcements") or []:
            when = pd.to_datetime(a.get("date"), errors="coerce", format="mixed")
            if pd.isna(when) or (category and a.get("category") != category):
                continue
            rows.append({"symbol": sym, "company_name": name, "date": when.date(), "category": a.get("category"),
                         "title": a.get("title") or "", "pdf_url": a.get("pdf_url")})
    if rows:
        names = store.symbols.set_index("symbol")["company_name"]
        for r in rows:
            r["company_name"] = r["company_name"] or names.get(r["symbol"])
    rows.sort(key=lambda r: r["date"], reverse=True)
    return rows[:limit]


@app.post("/api/chat", response_model=schemas.ChatResponse)
def chat(req: schemas.ChatRequest, store: DataStore = Depends(get_store)):
    """StockNova AI chat: answers from our own data; other questions go to the local LLM (Ollama)."""
    return Assistant(store).answer(req.message[:1000])


@app.get("/api/model/performance", response_model=list[schemas.ModelPerformance])
def model_performance(store: DataStore = Depends(get_store)):
    """Evaluation of every trained model (LightGBM and, once trained, deep learning)."""
    out = []
    for model, h in store.model_runs():
        meta = store.model_file(h, "meta.json", model)
        ev = store.model_file(h, "evaluation.json", model)
        out.append(schemas.ModelPerformance(
            model=model, model_label=MODEL_LABELS.get(model, model),
            horizon=h, trained_at=meta["trained_at"], train_start=str(meta["train_start"]),
            train_end=str(meta["train_end"]), train_rows=meta["train_rows"],
            overall=ev["overall"], folds=ev["folds"], backtest_summary=ev["backtest_summary"],
            equity_curve=ev["equity_curve"], feature_importance=ev["feature_importance"],
        ))
    return out


@app.get("/api/model/live", response_model=schemas.LiveTrackRecord)
def model_live(store: DataStore = Depends(get_store)):
    """Live track record: predictions saved on the day vs what happened, plus data freshness."""
    record = store.live_track_record
    if record is None:
        raise HTTPException(status_code=404, detail="Live track record not built yet")
    return record


HOST = "127.0.0.1"
# 8000 is taken by another project (HRMS) on the dev machine. Override with PSX_API_PORT.
DEFAULT_PORT = 8010


def api_port() -> int:
    return int(os.environ.get("PSX_API_PORT", DEFAULT_PORT))


def port_in_use(host: str, port: int) -> bool:
    """True if something already accepts connections on host:port.

    Checked explicitly because on Windows a second server can sometimes bind 127.0.0.1:port
    while another app listens on 0.0.0.0:port, silently stealing that app's local traffic.
    """
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(0.5)
        return s.connect_ex((host, port)) == 0


def run() -> None:
    import uvicorn

    port = api_port()
    if port_in_use(HOST, port):
        raise SystemExit(
            f"Port {port} is already in use by another application. Not starting, so it is "
            f"left untouched. Pick a free port, e.g.:  $env:PSX_API_PORT=8020; psx-api"
        )
    uvicorn.run("psx_ai.api.main:app", host=HOST, port=port)


if __name__ == "__main__":
    run()
