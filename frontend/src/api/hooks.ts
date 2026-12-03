import { useMutation, useQueries, useQuery } from "@tanstack/react-query";
import type {
  Announcement, BreadthPoint, Candle, ChatResponse, CompanyHealth, DividendRow, NewsItem, Fundamentals, IndexCard, IndexHistory, LiveTrackRecord, MarketSummary, ModelPerformance, Movers, Overview,
  PredictionList, Range, ScreenerRow, SectorRow, SeriesPoint, SignalLabel, StockProfile, TradeSetup,
  StockDetail, SymbolInfo,
} from "./types";

export class ApiError extends Error {
  constructor(public status: number, message: string) {
    super(message);
  }
}

async function get<T>(path: string): Promise<T> {
  const res = await fetch(`/api${path}`);
  if (!res.ok) {
    const body = await res.json().catch(() => ({}));
    throw new ApiError(res.status, body.detail ?? `Request failed (${res.status})`);
  }
  return res.json();
}

async function post<T>(path: string, body: unknown): Promise<T> {
  const res = await fetch(`/api${path}`, {
    method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body),
  });
  if (!res.ok) {
    const data = await res.json().catch(() => ({}));
    throw new ApiError(res.status, data.detail ?? `Request failed (${res.status})`);
  }
  return res.json();
}

// Data changes once per trading day, so cache generously.
const STALE = 5 * 60 * 1000;

export const useOverview = () =>
  useQuery({ queryKey: ["overview"], queryFn: () => get<Overview>("/overview"), staleTime: STALE });

export const useMovers = (limit = 5) =>
  useQuery({ queryKey: ["movers", limit], queryFn: () => get<Movers>(`/movers?limit=${limit}`), staleTime: STALE });

export const useIndexHistory = (range: Range) =>
  useQuery({
    queryKey: ["index", range],
    queryFn: () => get<SeriesPoint[]>(`/index/history?range=${range}`),
    staleTime: STALE,
  });

export const useSymbols = (q: string, limit = 8, activeOnly = true) =>
  useQuery({
    queryKey: ["symbols", q, limit, activeOnly],
    queryFn: () =>
      get<SymbolInfo[]>(`/symbols?q=${encodeURIComponent(q)}&limit=${limit}&active_only=${activeOnly}`),
    staleTime: STALE,
  });

export const useStock = (symbol: string | undefined) =>
  useQuery({
    queryKey: ["stock", symbol],
    queryFn: () => get<StockDetail>(`/stocks/${symbol}`),
    enabled: !!symbol,
    staleTime: STALE,
    retry: (count, err) => !(err instanceof ApiError && err.status === 404) && count < 2,
  });

export const useStockHistory = (symbol: string | undefined, range: Range) =>
  useQuery({
    queryKey: ["history", symbol, range],
    queryFn: () => get<Candle[]>(`/stocks/${symbol}/history?range=${range}`),
    enabled: !!symbol,
    staleTime: STALE,
  });

export const usePredictions = (horizon: number, signal?: SignalLabel) =>
  useQuery({
    queryKey: ["predictions", horizon, signal],
    queryFn: () =>
      get<PredictionList>(`/predictions?horizon=${horizon}${signal ? `&signal=${signal}` : ""}`),
    staleTime: STALE,
  });

export const useModelPerformance = () =>
  useQuery({
    queryKey: ["model-performance"],
    queryFn: () => get<ModelPerformance[]>("/model/performance"),
    staleTime: STALE,
  });

export const useLiveTrackRecord = () =>
  useQuery({
    queryKey: ["model-live"],
    queryFn: () => get<LiveTrackRecord>("/model/live"),
    staleTime: STALE,
    retry: false,
  });

export const useScreener = () =>
  useQuery({
    queryKey: ["screener"],
    queryFn: () => get<{ as_of: string; items: ScreenerRow[] }>("/screener"),
    staleTime: STALE,
  });

export const useSectors = () =>
  useQuery({
    queryKey: ["sectors"],
    queryFn: () => get<{ as_of: string; items: SectorRow[] }>("/sectors"),
    staleTime: STALE,
  });

export const useBreadth = (range: Range) =>
  useQuery({
    queryKey: ["breadth", range],
    queryFn: () => get<BreadthPoint[]>(`/market/breadth?range=${range}`),
    staleTime: STALE,
  });

export const useIndices = () =>
  useQuery({ queryKey: ["indices"], queryFn: () => get<IndexCard[]>("/indices"), staleTime: STALE });

export const useIndexChart = (code: string, range: Range) =>
  useQuery({
    queryKey: ["index-history", code, range],
    queryFn: () => get<IndexHistory>(`/indices/${code}/history?range=${range}`),
    staleTime: STALE,
  });

export const useMarketSummary = () =>
  useQuery({ queryKey: ["market-summary"], queryFn: () => get<MarketSummary>("/market/summary"), staleTime: STALE });

export const useStockProfile = (symbol: string | undefined) =>
  useQuery({
    queryKey: ["stock-profile", symbol],
    queryFn: () => get<StockProfile>(`/stocks/${symbol}/profile`),
    enabled: !!symbol,
    staleTime: STALE,
  });

/** Raw (as quoted) daily closes for several symbols, e.g. to value a portfolio over time. */
export const useHistories = (symbols: string[], range: Range = "1Y") =>
  useQueries({
    queries: symbols.map((s) => ({
      queryKey: ["history-raw", s, range],
      queryFn: () => get<Candle[]>(`/stocks/${s}/history?range=${range}&adjusted=false`),
      staleTime: STALE,
    })),
  });

export const useCompanyHealth = (symbol: string | undefined) =>
  useQuery({
    queryKey: ["health", symbol],
    queryFn: () => get<CompanyHealth>(`/stocks/${symbol}/health`),
    enabled: !!symbol,
    staleTime: STALE,
    retry: (count, e) => !(e instanceof ApiError && e.status === 404) && count < 2,
  });

export const useFundamentals = (symbol: string | undefined) =>
  useQuery({
    queryKey: ["fundamentals", symbol],
    queryFn: () => get<Fundamentals>(`/stocks/${symbol}/fundamentals`),
    enabled: !!symbol,
    staleTime: STALE,
  });

export const useTradeSetup = (symbol: string | undefined) =>
  useQuery({
    queryKey: ["trade-setup", symbol],
    queryFn: () => get<TradeSetup>(`/trading/setup/${symbol}`),
    enabled: !!symbol,
    staleTime: STALE,
  });

export const useChat = () =>
  useMutation({ mutationFn: (message: string) => post<ChatResponse>("/chat", { message }) });

export const useNews = (category?: string, limit = 60) =>
  useQuery({
    queryKey: ["news", category, limit],
    queryFn: () => get<{ items: NewsItem[]; sentiment_method: string }>(
      `/news?limit=${limit}${category ? `&category=${encodeURIComponent(category)}` : ""}`),
    staleTime: STALE,
  });

export const useAnnouncements = (symbols?: string[], limit = 30) =>
  useQuery({
    queryKey: ["announcements", symbols?.join(","), limit],
    queryFn: () => get<Announcement[]>(
      `/announcements?limit=${limit}${symbols?.length ? `&symbols=${symbols.join(",")}` : ""}`),
    staleTime: STALE,
  });

export const useDividends = () =>
  useQuery({
    queryKey: ["dividends"],
    queryFn: () => get<{ as_of: string; horizons: number[]; items: DividendRow[] }>("/dividends"),
    staleTime: STALE,
  });
