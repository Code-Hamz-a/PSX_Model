// Mirrors src/psx_ai/api/schemas.py

export interface Quote {
  symbol: string;
  company_name: string | null;
  date: string;
  open: number | null;
  high: number | null;
  low: number | null;
  close: number | null;
  ldcp: number | null;
  change: number | null;
  change_pct: number | null;
  volume: number;
  value: number | null;
}

export interface Overview {
  as_of: string;
  market_status: { is_open: boolean; label: string; note: string };
  index: { name: string; description: string; value: number; change: number; change_pct: number };
  top_gainer: Quote | null;
  top_loser: Quote | null;
  most_active: Quote | null;
  breadth: { advancers: number; decliners: number; unchanged: number };
}

export interface Movers {
  as_of: string;
  gainers: Quote[];
  losers: Quote[];
  active: Quote[];
  value: Quote[];
}

export interface SeriesPoint {
  date: string;
  value: number;
}

export interface Candle {
  date: string;
  open: number | null;
  high: number | null;
  low: number | null;
  close: number;
  volume: number;
}

export interface SymbolInfo {
  symbol: string;
  company_name: string | null;
  sector: string;
  is_active: boolean;
}

export type SignalLabel = "BUY" | "HOLD" | "SELL";

export interface Signal {
  horizon: number;
  prob: number;
  rank: number;
  signal: SignalLabel;
  prob_lgbm: number | null;
  prob_dl: number | null;
}

export interface StockDetail {
  symbol: string;
  company_name: string | null;
  sector: string;
  is_active: boolean;
  in_universe: boolean;
  quote: Quote;
  high_52w: number | null;
  low_52w: number | null;
  avg_volume_20: number | null;
  technicals: {
    rsi_14: number | null;
    dist_sma_50: number | null;
    dist_sma_200: number | null;
    pos_52w: number | null;
    volatility_20: number | null;
    ret_5: number | null;
    ret_20: number | null;
  } | null;
  signals: Signal[];
  signal_source: string | null;
}

export interface Prediction {
  symbol: string;
  company_name: string | null;
  sector: string | null;
  close: number;
  prob: number;
  rank: number;
  signal: SignalLabel;
  prob_lgbm: number | null;
  prob_dl: number | null;
  change_pct: number | null;
  score: number | null;
  label: string | null;
  exp_return_5: number | null;
  exp_hit_5: number | null;
  target_5: number | null;
  exp_return_20: number | null;
  exp_hit_20: number | null;
  target_20: number | null;
  exp_return: number | null;
  exp_hit: number | null;
  target: number | null;
  volume: number | null;
  health: HealthStatus;
  health_year: number | null;
}

export interface PredictionList {
  as_of: string;
  horizon: number;
  source: string | null;
  horizons: number[];
  items: Prediction[];
}

export interface ModelPerformance {
  model: string;
  model_label: string;
  horizon: number;
  trained_at: string;
  train_start: string;
  train_end: string;
  train_rows: number;
  overall: Record<string, number>;
  folds: Array<Record<string, number | string>>;
  backtest_summary: { strategy: Record<string, number | null>; benchmark: Record<string, number | null> };
  equity_curve: Array<{ date: string; strategy: number; benchmark: number }>;
  feature_importance: Array<{ feature: string; gain: number }>;
}

export type HealthStatus = "Strong" | "Average" | "Weak" | null;

export interface HealthMeasure {
  key: string;
  label: string;
  group: string;
  better: "higher" | "lower" | "none";
  value: number | null;
  peer_median: number | null;
  peers: "sector" | "all";
  status: HealthStatus;
  flag: string | null;
  note: string | null;
}

export interface CompanyHealth {
  symbol: string;
  kind: "company" | "bank";
  sector: string;
  fiscal_year: number;
  period_end: string;
  groups: Array<{ group: string; status: HealthStatus }>;
  measures: HealthMeasure[];
  history: Array<Record<string, number | boolean | null>>;
  years_available: number[];
  overall: HealthStatus;
  source: string;
}

export interface LiveHorizon {
  horizon: number;
  saved_sessions: number;
  matured_sessions: number;
  min_sessions: number;
  status: "ok" | "too_early";
  backtest_auc: number | null;
  auc?: number;
  sessions_auc_above_half?: number;
  buy_hit?: number;
  sell_hit?: number;
  buy_return?: number;
  sell_return?: number;
  first_session?: string;
  last_session?: string;
}

export interface LiveTrackRecord {
  generated: string;
  rules: { late_days: number; min_sessions: number };
  horizons: LiveHorizon[];
  daily: Record<string, Array<Record<string, number | string | null>>>;
  missing_sessions: string[];
  late_sessions: string[];
  freshness: Array<{ source: string; label: string; latest: string | null; age_days: number | null; limit_days: number | null; ok: boolean }>;
}

export type Range = "1M" | "3M" | "6M" | "1Y" | "5Y" | "ALL";

export interface ScreenerRow {
  symbol: string;
  company_name: string | null;
  sector: string;
  close: number;
  change_pct: number | null;
  volume: number;
  traded_value: number | null;
  traded_value_20: number | null;
  ret_1w: number | null;
  ret_1m: number | null;
  ret_3m: number | null;
  ret_6m?: number | null;
  ret_ytd: number | null;
  ret_1y: number | null;
  rsi_14: number | null;
  dist_sma_50: number | null;
  dist_sma_200: number | null;
  pos_52w: number | null;
  vol_20: number | null;
  prob_5: number | null;
  signal_5: SignalLabel | null;
  prob_20: number | null;
  signal_20: SignalLabel | null;
}

export interface SectorRow {
  sector: string;
  stocks: number;
  advancers: number;
  decliners: number;
  traded_value: number;
  change_pct: number | null;
  ret_1w: number | null;
  ret_1m: number | null;
  ret_3m: number | null;
  ret_6m: number | null;
  ret_1y: number | null;
  ret_ytd: number | null;
  /** Sum of shares x price over members with a known share count (PSX company pages). */
  market_cap: number | null;
  /** Median-member path over the last 30 sessions, starting near 100. */
  trend: number[];
  best_symbol: string | null;
  best_change: number | null;
  worst_symbol: string | null;
  worst_change: number | null;
}

export interface BreadthPoint {
  date: string;
  advancers: number;
  decliners: number;
  traded_value: number;
  index: number | null;
}

export interface IndexCard {
  code: string;
  name: string;
  as_of: string;
  value: number;
  change: number;
  change_pct: number;
  high: number | null;
  low: number | null;
  prev_close: number | null;
  spark: number[];
}

export interface IndexHistory {
  code: string;
  name: string;
  note: string;
  points: Array<{ date: string; value: number; official: boolean }>;
}

export interface StatChange {
  value: number | null;
  change_pct: number | null;
}

export interface MarketSummary {
  as_of: string;
  market_cap: StatChange;
  volume: StatChange;
  traded_value: StatChange;
  turnover_pct: StatChange;
  companies_traded: StatChange;
  advancers: number;
  decliners: number;
  unchanged: number;
  market_cap_coverage: string;
}

export interface Peer {
  symbol: string;
  company_name: string | null;
  close: number;
  change_pct: number | null;
  ret_1m: number | null;
  ret_1y: number | null;
  pe: number | null;
  market_cap: number | null;
  signal_5: SignalLabel | null;
  is_self: boolean;
}

export interface CompanyInfo {
  profile: {
    description: string | null;
    key_people: Array<{ name: string; role: string }>;
    address: string | null;
    website: string | null;
    registrar: string | null;
    auditor: string | null;
    fiscal_year_end: string | null;
  };
  equity: { market_cap_thousands?: number; shares?: number; free_float_shares?: number; free_float_pct?: number };
  financials: { annual?: Record<string, Record<string, number | null>>; quarterly?: Record<string, Record<string, number | null>> };
  ratios: Record<string, Record<string, number | null>>;
  announcements: Array<{ category: string; date: string; title: string; pdf_url: string | null }>;
  fetched_on: string;
  source_url: string;
}

export interface StockProfile {
  symbol: string;
  as_of: string;
  day_low: number | null;
  day_high: number | null;
  low_52w: number | null;
  high_52w: number | null;
  eps: number | null;
  eps_period: string | null;
  pe: number | null;
  sector_pe: number | null;
  dividend_yield: number | null;
  dividend_ttm: number | null;
  market_cap: number | null;
  shares: number | null;
  free_float_pct: number | null;
  beta: number | null;
  net_margin_pct: number | null;
  eps_growth_pct: number | null;
  performance: Record<string, number | null>;
  risk: { method: string; atr_14: number | null; range_5?: [number, number]; range_20?: [number, number]; stop_2atr?: number };
  reasoning: string[];
  corporate_actions: Array<{ date: string; description: string }>;
  peers: Peer[];
  company: CompanyInfo | null;
}

export interface RatioCard {
  key: string;
  label: string;
  unit: string;
  better: string;
  value: number | null;
  sector_median: number | null;
  tag: string | null;
}

export interface FinancialPoint {
  period: string;
  revenue: number | null;
  revenue_label: string;
  net_profit: number | null;
  eps: number | null;
}

export interface Fundamentals {
  symbol: string;
  company_name: string | null;
  sector: string | null;
  close: number;
  as_of: string;
  profile_fetched_on: string | null;
  sector_size: number;
  ratios: RatioCard[];
  highlights: Array<{ label: string; value: number | null; unit: string; yoy: number | null; period: string | null }>;
  annual: FinancialPoint[];
  quarterly: FinancialPoint[];
  ratio_history: Array<Record<string, number | string | null>>;
  performance: Array<{ period: string; stock: number | null; sector: number | null; kse100: number | null }>;
  equity: { shares?: number | null; free_float_shares?: number | null; free_float_pct?: number | null; market_cap?: number | null };
  announcements: Array<{ category: string; date: string; title: string; pdf_url: string | null }>;
}

export interface TradeSetup {
  symbol: string;
  company_name: string | null;
  date: string;
  open: number | null;
  high: number;
  low: number;
  close: number;
  volume: number;
  pivots: { pivot: number; r1: number; s1: number; r2: number; s2: number; r3: number; s3: number };
  atr_14: number | null;
  setup: { entry: number; stop_loss: number; take_profit_1: number; take_profit_2: number; risk_reward: number | null; method: string };
  typical_range_pct: number | null;
  expected_range: [number, number] | null;
  signal: { prob: number; score: number | null; label: string | null; signal: string | null; expected_return: number | null; hit_rate: number | null } | null;
}

export type ChatColumnKind = "symbol" | "text" | "price" | "pct" | "signed" | "score" | "signal" | "int" | "ratio";

export interface ChatTable {
  type: "table";
  title: string;
  columns: Array<{ key: string; label: string; kind: ChatColumnKind }>;
  rows: Array<Record<string, string | number | null>>;
}

export interface ChatResponse {
  reply: string;
  blocks: ChatTable[];
  as_of: string;
  /** "data" (our pipeline outputs), "llm:<model>" (local Ollama) or "help". */
  source: string;
  followups: string[];
  disclaimer: string | null;
}

export interface NewsItem {
  id: string;
  published: string;
  source: string;
  title: string;
  summary: string;
  link: string;
  image: string | null;
  category: string;
  tags: string[];
  symbols: string[];
  sector: string | null;
  /** Word-list (lexicon) score, not a trained model. */
  sentiment: "Positive" | "Negative" | "Neutral";
  sentiment_score: number;
}

export interface Announcement {
  symbol: string;
  company_name: string | null;
  date: string;
  category: string | null;
  title: string;
  pdf_url: string | null;
}

export interface DividendRow {
  symbol: string;
  company_name: string | null;
  sector: string;
  close: number;
  change_pct: number | null;
  ret_1y: number | null;
  traded_value_20: number;
  market_cap: number | null;
  /** Estimated cash dividends of the last 12 months, on today's share basis. */
  dps_ttm: number;
  payments_ttm: number;
  yield_ttm: number;
  avg_yield_5y: number;
  years_paid_5y: number;
  last_ex_date: string;
  last_dps: number;
  /** By horizon in sessions; empty for stocks outside the 150 the AI rates. */
  signals: Record<string, { score: number; label: string }>;
}
