"""In-memory read-only access to the pipeline outputs.

Each file is loaded on first use and reloaded automatically when it changes on disk
(e.g. after the daily `psx-build-dataset` / `psx-predict` run), so the API never needs a
restart to pick up new data.
"""

from __future__ import annotations

import json
import threading
from pathlib import Path
from typing import Any, Callable

import numpy as np
import pandas as pd

from psx_ai.api.analytics import (
    breadth_history, build_snapshot, dividend_table, sector_performance, sector_trends,
)
from psx_ai.api import health
from psx_ai.config import PROJECT_ROOT, data_path, load_config

EOD_COLUMNS = [
    "date", "symbol", "company_name", "open", "high", "low", "close", "volume", "ldcp",
    "adj_open", "adj_high", "adj_low", "adj_close", "traded",
]
FEATURE_SNAPSHOT_COLUMNS = [
    "date", "symbol", "in_universe", "mkt_ret_1",
    "rsi_14", "dist_sma_50", "dist_sma_200", "pos_52w", "vol_20", "ret_5", "ret_20",
]


class _Cached:
    def __init__(self, path: Path, loader: Callable[[Path], Any]):
        self.path, self.loader = path, loader
        self._mtime: float | None = None
        self._value: Any = None
        self._lock = threading.Lock()

    def get(self) -> Any:
        mtime = self.path.stat().st_mtime  # raises FileNotFoundError if pipeline not run
        with self._lock:
            if mtime != self._mtime:
                self._value, self._mtime = self.loader(self.path), mtime
            return self._value


def _load_eod(path: Path) -> pd.DataFrame:
    return pd.read_parquet(path, columns=EOD_COLUMNS).sort_values(["symbol", "date"])


def _load_features(path: Path) -> dict[str, pd.DataFrame]:
    f = pd.read_parquet(path, columns=FEATURE_SNAPSHOT_COLUMNS)
    market = f.groupby("date")["mkt_ret_1"].first().fillna(0.0)
    index = pd.DataFrame({"value": 1000 * np.exp(market.cumsum())})
    latest = f.sort_values("date").groupby("symbol").tail(1).set_index("symbol")
    return {"index": index, "latest": latest}


def _load_companies(index_path: Path) -> dict[str, dict]:
    companies = {}
    for f in (index_path.parent / "companies").glob("*.json"):
        companies[f.stem] = json.loads(f.read_text(encoding="utf-8"))
    return companies


def _load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


class DataStore:
    def __init__(self, processed: Path | None = None, models: Path | None = None):
        processed = processed or data_path("processed")
        self.models_dir = models or PROJECT_ROOT / "models"
        self._eod = _Cached(processed / "eod_equities.parquet", _load_eod)
        self._symbols = _Cached(processed / "symbols.parquet", pd.read_parquet)
        self._features = _Cached(processed / "features.parquet", _load_features)
        self._predictions = _Cached(processed / "predictions_latest.parquet", pd.read_parquet)
        self._indices_official = _Cached(processed / "indices_official.parquet", pd.read_parquet)
        self._indices_history = _Cached(processed / "indices_history.parquet", pd.read_parquet)
        self._companies = _Cached(processed / "knowledge" / "index.json", _load_companies)
        self._news = _Cached(processed / "news.parquet", pd.read_parquet)
        self._actions = _Cached(processed / "corporate_actions.parquet", pd.read_parquet)
        self._live = _Cached(processed / "live_track_record.json", _load_json)
        self._sbp = _Cached(processed / "sbp_items.parquet", pd.read_parquet)
        self._banks = _Cached(processed / "bank_items.parquet", pd.read_parquet)
        self._json: dict[Path, _Cached] = {}
        self._derived_cache: dict[str, tuple[tuple, Any]] = {}

    @property
    def eod(self) -> pd.DataFrame:
        return self._eod.get()

    @property
    def symbols(self) -> pd.DataFrame:
        return self._symbols.get()

    @property
    def market_index(self) -> pd.DataFrame:
        return self._features.get()["index"]

    @property
    def latest_features(self) -> pd.DataFrame:
        return self._features.get()["latest"]

    @property
    def indices_official(self) -> pd.DataFrame:
        return self._indices_official.get()

    @property
    def indices_history(self) -> pd.DataFrame:
        return self._indices_history.get()

    @property
    def companies(self) -> dict[str, dict]:
        """Parsed PSX company pages by symbol (reloaded when the knowledge base is rebuilt)."""
        try:
            return self._companies.get()
        except FileNotFoundError:
            return {}

    @property
    def news(self) -> pd.DataFrame:
        """Tagged RSS business news, newest first (empty until psx-update-news has run)."""
        try:
            return self._news.get()
        except FileNotFoundError:
            return pd.DataFrame(columns=["id", "published", "source", "title", "summary", "link", "image",
                                         "category", "tags", "symbols", "sector", "sentiment", "sentiment_score"])

    @property
    def predictions(self) -> pd.DataFrame:
        return self._predictions.get()

    def _derived(self, name: str, inputs: tuple, build: Callable[[], Any]) -> Any:
        """Memoise a value computed from cached inputs; rebuilt when any input reloads."""
        key = tuple(id(x) for x in inputs)
        cached = self._derived_cache.get(name)
        if cached is None or cached[0] != key:
            cached = (key, build())
            self._derived_cache[name] = cached
        return cached[1]

    @property
    def snapshot(self) -> pd.DataFrame:
        inputs = (self.eod, self.symbols, self.latest_features, self.predictions)
        return self._derived("snapshot", inputs, lambda: build_snapshot(*inputs))

    @property
    def sectors(self) -> pd.DataFrame:
        snap, companies, eod = self.snapshot, self.companies, self.eod

        def build():
            shares = {s: c.get("equity", {}).get("shares") for s, c in companies.items()}
            out = sector_performance(snap, shares)
            trends = sector_trends(eod, snap)
            out["trend"] = out["sector"].map(lambda s: trends.get(s, []))
            return out

        return self._derived("sectors", (snap, companies, eod), build)

    @property
    def company_news(self) -> dict[str, list[dict]]:
        """symbol -> news articles naming that company, newest first (psx_ai.news.companies)."""
        news, companies, snap = self.news, self.companies, self.snapshot

        def build():
            from psx_ai.news.companies import match_company_news, names_for_matching
            return match_company_news(news, names_for_matching(snap, companies))

        return self._derived("company_news", (news, companies, snap), build)

    @property
    def actions(self) -> pd.DataFrame:
        """Detected corporate actions (empty until psx-build-dataset has run)."""
        try:
            return self._actions.get()
        except FileNotFoundError:
            return pd.DataFrame()

    @property
    def dividends(self) -> pd.DataFrame:
        snap, actions, preds, companies = self.snapshot, self.actions, self.predictions, self.companies

        def build():
            shares = {s: c.get("equity", {}).get("shares") for s, c in companies.items()}
            return dividend_table(snap, actions, preds, self.eod["date"].max(), shares)

        return self._derived("dividends", (snap, actions, preds, companies), build)

    def health_table(self, kind: str) -> tuple[pd.DataFrame, dict, dict] | None:
        """Health measures ranked against sector peers, for "company" (SBP non-financial) or
        "bank" (SBP financial sector). None when that SBP file has not been built."""
        cfg = load_config("fundamentals")["health"]
        try:
            items = (self._sbp if kind == "company" else self._banks).get()
        except FileNotFoundError:
            return None
        specs = cfg["companies" if kind == "company" else "banks"]
        sectors = self.symbols.set_index("symbol")["sector"]

        def build():
            measures = (health.company_measures(items, cfg["basis_change"]) if kind == "company"
                        else health.bank_measures(items))
            return health.peer_ranks(measures, sectors, specs, cfg["min_peers"])

        return self._derived(f"health_{kind}", (items, self.symbols), build), specs, cfg

    @property
    def health_badges(self) -> pd.DataFrame:
        """Overall health badge and fiscal year per symbol (banks first, as on the health page)."""
        tables = {kind: self.health_table(kind) for kind in ("bank", "company")}
        as_of = self.eod["date"].max()

        def build():
            parts = [health.health_badges(*t, kind, as_of) for kind, t in tables.items() if t is not None]
            out = pd.concat(parts) if parts else pd.DataFrame(columns=["health", "health_year"])
            return out[~out.index.duplicated(keep="first")]

        return self._derived("health_badges", (*(t[0] for t in tables.values() if t is not None), self.eod), build)

    @property
    def live_track_record(self) -> dict | None:
        """Live track record and data freshness (None until psx-live-check or psx-daily has run)."""
        try:
            return self._live.get()
        except FileNotFoundError:
            return None

    @property
    def breadth(self) -> pd.DataFrame:
        eod = self.eod
        return self._derived("breadth", (eod,), lambda: breadth_history(eod))

    def model_file(self, horizon: int, name: str, model: str = "lgbm") -> Any:
        path = self.models_dir / f"{model}_h{horizon}" / name
        if path not in self._json:
            self._json[path] = _Cached(path, _load_json)
        return self._json[path].get()

    def horizons(self) -> list[int]:
        """Horizons of the production (LightGBM) model that drives the live signals."""
        return sorted(h for m, h in self.model_runs() if m == "lgbm")

    def model_runs(self) -> list[tuple[str, int]]:
        """(model, horizon) for every evaluated model dir, e.g. lgbm_h5, dl_lstm_h20.

        Smoke-test runs are ignored.
        """
        runs = []
        for p in self.models_dir.glob("*_h*"):
            model, _, h = p.name.rpartition("_h")
            if h.isdigit() and "smoke" not in model and (p / "evaluation.json").exists() and (p / "meta.json").exists():
                runs.append((model, int(h)))
        order = {"ensemble": 0, "lgbm": 1, "dl_lstm": 2, "dl_transformer": 3}
        return sorted(runs, key=lambda r: (order.get(r[0], 9), r[0], r[1]))
