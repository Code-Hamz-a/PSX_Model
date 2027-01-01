"""Response models (also documented at /docs)."""

from __future__ import annotations

from datetime import date, datetime

from pydantic import BaseModel


class Quote(BaseModel):
    symbol: str
    company_name: str | None = None
    date: date
    open: float | None = None
    high: float | None = None
    low: float | None = None
    close: float | None = None
    ldcp: float | None = None
    change: float | None = None
    change_pct: float | None = None
    volume: int
    value: float | None = None


class MarketStatus(BaseModel):
    is_open: bool
    label: str
    note: str


class IndexSnapshot(BaseModel):
    name: str
    description: str
    value: float
    change: float
    change_pct: float


class Breadth(BaseModel):
    advancers: int
    decliners: int
    unchanged: int


class Overview(BaseModel):
    as_of: date
    market_status: MarketStatus
    index: IndexSnapshot
    top_gainer: Quote | None
    top_loser: Quote | None
    most_active: Quote | None
    breadth: Breadth


class Movers(BaseModel):
    as_of: date
    gainers: list[Quote]
    losers: list[Quote]
    active: list[Quote]
    value: list[Quote] = []


class IndexCard(BaseModel):
    code: str
    name: str
    as_of: date
    value: float
    change: float
    change_pct: float
    high: float | None
    low: float | None
    prev_close: float | None
    spark: list[float]


class IndexPoint(BaseModel):
    date: date
    value: float
    official: bool


class IndexHistory(BaseModel):
    code: str
    name: str
    note: str
    points: list[IndexPoint]


class StatChange(BaseModel):
    value: float | None
    change_pct: float | None


class MarketSummary(BaseModel):
    as_of: date
    market_cap: StatChange
    volume: StatChange
    traded_value: StatChange
    turnover_pct: StatChange
    companies_traded: StatChange
    advancers: int
    decliners: int
    unchanged: int
    market_cap_coverage: str


class SeriesPoint(BaseModel):
    date: date
    value: float


class Candle(BaseModel):
    date: date
    open: float | None
    high: float | None
    low: float | None
    close: float
    volume: int


class SymbolInfo(BaseModel):
    symbol: str
    company_name: str | None
    sector: str
    is_active: bool


class Signal(BaseModel):
    horizon: int
    prob: float
    rank: float
    signal: str
    prob_lgbm: float | None = None
    prob_dl: float | None = None


class Technicals(BaseModel):
    rsi_14: float | None
    dist_sma_50: float | None
    dist_sma_200: float | None
    pos_52w: float | None
    volatility_20: float | None
    ret_5: float | None
    ret_20: float | None


class StockDetail(BaseModel):
    symbol: str
    company_name: str | None
    sector: str
    is_active: bool
    in_universe: bool
    quote: Quote
    high_52w: float | None
    low_52w: float | None
    avg_volume_20: float | None
    technicals: Technicals | None
    signals: list[Signal]
    signal_source: str | None = None


class Prediction(BaseModel):
    symbol: str
    company_name: str | None
    sector: str | None
    close: float
    prob: float
    rank: float
    signal: str
    prob_lgbm: float | None = None
    prob_dl: float | None = None
    change_pct: float | None = None
    score: float | None = None
    label: str | None = None
    # Historical out-of-sample return of stocks in the same AI-score band (not a price forecast).
    exp_return_5: float | None = None
    exp_hit_5: float | None = None
    target_5: float | None = None
    exp_return_20: float | None = None
    exp_hit_20: float | None = None
    target_20: float | None = None
    # Same, for the requested horizon.
    exp_return: float | None = None
    exp_hit: float | None = None
    target: float | None = None
    volume: int | None = None
    # Company health badge from SBP data (Strong / Average / Weak; not a prediction) and its
    # fiscal year. None for companies without recent SBP data.
    health: str | None = None
    health_year: int | None = None


class PredictionList(BaseModel):
    as_of: date
    horizon: int
    source: str | None = None
    # Every horizon with live predictions (sessions ahead), e.g. [5, 20].
    horizons: list[int] = []
    items: list[Prediction]


class ScreenerRow(BaseModel):
    symbol: str
    company_name: str | None
    sector: str
    close: float
    change_pct: float | None
    volume: int
    traded_value: float | None
    traded_value_20: float | None
    ret_1w: float | None = None
    ret_1m: float | None = None
    ret_3m: float | None = None
    ret_6m: float | None = None
    ret_ytd: float | None = None
    ret_1y: float | None = None
    rsi_14: float | None
    dist_sma_50: float | None
    dist_sma_200: float | None
    pos_52w: float | None
    vol_20: float | None
    prob_5: float | None = None
    signal_5: str | None = None
    prob_20: float | None = None
    signal_20: str | None = None


class Screener(BaseModel):
    as_of: date
    items: list[ScreenerRow]


class SectorRow(BaseModel):
    sector: str
    stocks: int
    advancers: int
    decliners: int
    traded_value: float
    change_pct: float | None
    ret_1w: float | None
    ret_1m: float | None
    ret_3m: float | None
    ret_6m: float | None = None
    ret_1y: float | None = None
    ret_ytd: float | None
    market_cap: float | None = None
    trend: list[float] = []
    best_symbol: str | None
    best_change: float | None
    worst_symbol: str | None
    worst_change: float | None


class Sectors(BaseModel):
    as_of: date
    items: list[SectorRow]


class BreadthPoint(BaseModel):
    date: date
    advancers: int
    decliners: int
    traded_value: float
    index: float | None


class Peer(BaseModel):
    symbol: str
    company_name: str | None
    close: float
    change_pct: float | None
    ret_1m: float | None
    ret_1y: float | None
    pe: float | None
    market_cap: float | None
    signal_5: str | None
    is_self: bool


class StockProfile(BaseModel):
    symbol: str
    as_of: date
    day_low: float | None
    day_high: float | None
    low_52w: float | None
    high_52w: float | None
    eps: float | None
    eps_period: str | None
    pe: float | None
    sector_pe: float | None
    dividend_yield: float | None
    dividend_ttm: float | None
    market_cap: float | None
    shares: float | None
    free_float_pct: float | None
    beta: float | None
    net_margin_pct: float | None
    eps_growth_pct: float | None
    performance: dict[str, float | None]
    risk: dict
    reasoning: list[str]
    corporate_actions: list[dict]
    peers: list[Peer]
    company: dict | None


class RatioCard(BaseModel):
    key: str
    label: str
    unit: str
    better: str
    value: float | None
    sector_median: float | None
    tag: str | None


class Fundamentals(BaseModel):
    symbol: str
    company_name: str | None
    sector: str | None
    close: float
    as_of: date
    profile_fetched_on: str | None
    sector_size: int
    ratios: list[RatioCard]
    highlights: list[dict]
    annual: list[dict]
    quarterly: list[dict]
    ratio_history: list[dict]
    performance: list[dict]
    equity: dict
    announcements: list[dict]


class TradeSetup(BaseModel):
    symbol: str
    company_name: str | None
    date: date
    open: float | None
    high: float
    low: float
    close: float
    volume: int
    pivots: dict[str, float]
    atr_14: float | None
    setup: dict
    typical_range_pct: float | None
    expected_range: list[float] | None
    signal: dict | None


class ModelPerformance(BaseModel):
    model: str
    model_label: str
    horizon: int
    trained_at: str
    train_start: str
    train_end: str
    train_rows: int
    overall: dict[str, float]
    folds: list[dict]
    backtest_summary: dict[str, dict[str, float | None]]
    equity_curve: list[dict]
    feature_importance: list[dict]


class HealthMeasure(BaseModel):
    key: str
    label: str
    group: str
    better: str
    value: float | None
    peer_median: float | None
    peers: str  # "sector" or "all" (sector too small that year)
    status: str | None  # Strong / Average / Weak, None when not judged
    flag: str | None  # "basis_change": growth across a possible change in reporting
    note: str | None


class CompanyHealth(BaseModel):
    """SBP-based health of a company or bank, ranked against sector peers (not a prediction)."""
    symbol: str
    kind: str  # "company" (non-financial) or "bank"
    sector: str
    fiscal_year: int
    period_end: str
    groups: list[dict]
    measures: list[HealthMeasure]
    history: list[dict]
    years_available: list[int]
    overall: str | None = None  # one badge: Strong / Average / Weak, None if not rated
    source: str


class LiveTrackRecord(BaseModel):
    """Saved daily predictions compared with what happened afterwards (Phase 8)."""
    generated: str
    rules: dict[str, int]
    horizons: list[dict]
    daily: dict[str, list[dict]]
    missing_sessions: list[str]
    late_sessions: list[str]
    freshness: list[dict]


class ChatRequest(BaseModel):
    message: str


class ChatResponse(BaseModel):
    reply: str
    # Structured parts shown under the text, e.g. {"type": "table", "title", "columns", "rows"}.
    blocks: list[dict]
    as_of: date
    source: str  # "data" (our pipeline outputs), "llm:<model>" (local Ollama) or "help"
    followups: list[str]
    disclaimer: str | None = None


class NewsItem(BaseModel):
    id: str
    published: datetime
    source: str
    title: str
    summary: str
    link: str
    image: str | None
    category: str
    tags: list[str]
    symbols: list[str]
    sector: str | None
    sentiment: str  # lexicon-based: Positive / Negative / Neutral
    sentiment_score: int


class NewsList(BaseModel):
    items: list[NewsItem]
    sentiment_method: str


class DividendSignal(BaseModel):
    score: float
    label: str


class DividendRow(BaseModel):
    symbol: str
    company_name: str | None
    sector: str
    close: float
    change_pct: float | None
    ret_1y: float | None
    traded_value_20: float
    market_cap: float | None
    dps_ttm: float
    payments_ttm: int
    yield_ttm: float
    avg_yield_5y: float
    years_paid_5y: int
    last_ex_date: date
    last_dps: float
    # By horizon in sessions, e.g. {"5": {...}}; empty for stocks outside the 150 the AI rates.
    signals: dict[str, DividendSignal]


class Dividends(BaseModel):
    as_of: date
    horizons: list[int]
    items: list[DividendRow]


class Announcement(BaseModel):
    symbol: str
    company_name: str | None
    date: date
    category: str | None
    title: str
    pdf_url: str | None
