// Virtual (paper-trading) portfolio, stored in this browser.
import { useSyncExternalStore } from "react";

export const STARTING_CASH = 1_000_000;
/** Brokerage + fees per side, charged on trade value. */
export const FEE_RATE = 0.0015;

export interface Position {
  qty: number;
  /** Total cost including fees, so P&L is net of buying costs. */
  cost: number;
}

export type TxType = "BUY" | "SELL" | "DEPOSIT" | "WITHDRAW";

export interface Trade {
  time: string;
  /** Trading session whose closing price was used (YYYY-MM-DD). */
  session?: string;
  symbol: string;
  side: TxType;
  qty: number;
  price: number;
  fee: number;
  /** Net profit of a SELL vs its average cost (after fees). */
  realized?: number;
}

export interface PortfolioState {
  cash: number;
  positions: Record<string, Position>;
  trades: Trade[];
  realized: number;
  /** Starting cash + deposits - withdrawals (the money put in). */
  contributions?: number;
}

const KEY = "psx-ai.portfolio";
const EMPTY: PortfolioState = { cash: STARTING_CASH, positions: {}, trades: [], realized: 0, contributions: STARTING_CASH };

let state: PortfolioState = (() => {
  try {
    const raw = localStorage.getItem(KEY);
    return raw ? { ...EMPTY, ...(JSON.parse(raw) as PortfolioState) } : EMPTY;
  } catch {
    return EMPTY;
  }
})();
const listeners = new Set<() => void>();

function commit(next: PortfolioState) {
  state = next;
  try {
    localStorage.setItem(KEY, JSON.stringify(next));
  } catch {
    /* keep in memory only */
  }
  listeners.forEach((l) => l());
}

export const contributions = (p: PortfolioState) => p.contributions ?? STARTING_CASH;

/** Returns an error message, or null when the trade was executed. */
export function trade(symbol: string, side: "BUY" | "SELL", qty: number, price: number, session?: string): string | null {
  if (!Number.isInteger(qty) || qty <= 0) return "Quantity must be a whole number above 0.";
  const value = qty * price;
  const fee = value * FEE_RATE;
  const pos = state.positions[symbol] ?? { qty: 0, cost: 0 };
  const positions = { ...state.positions };
  let { cash, realized } = state;
  let tradeRealized: number | undefined;

  if (side === "BUY") {
    if (value + fee > cash) return `Not enough cash: need ${(value + fee).toFixed(0)}, have ${cash.toFixed(0)}.`;
    cash -= value + fee;
    positions[symbol] = { qty: pos.qty + qty, cost: pos.cost + value + fee };
  } else {
    if (qty > pos.qty) return `You hold only ${pos.qty} shares of ${symbol}.`;
    const costSold = (pos.cost / pos.qty) * qty;
    cash += value - fee;
    tradeRealized = value - fee - costSold;
    realized += tradeRealized;
    if (qty === pos.qty) delete positions[symbol];
    else positions[symbol] = { qty: pos.qty - qty, cost: pos.cost - costSold };
  }
  const t: Trade = { time: new Date().toISOString(), session, symbol, side, qty, price, fee, realized: tradeRealized };
  commit({ ...state, cash, positions, realized, trades: [t, ...state.trades] });
  return null;
}

/** Add or remove virtual cash. Returns an error message or null. */
export function moveCash(side: "DEPOSIT" | "WITHDRAW", amount: number, session?: string): string | null {
  if (!(amount > 0)) return "Enter an amount above 0.";
  if (side === "WITHDRAW" && amount > state.cash) return `You only have ${state.cash.toFixed(0)} in cash.`;
  const sign = side === "DEPOSIT" ? 1 : -1;
  const t: Trade = { time: new Date().toISOString(), session, symbol: "CASH", side, qty: 1, price: amount, fee: 0 };
  commit({
    ...state,
    cash: state.cash + sign * amount,
    contributions: contributions(state) + sign * amount,
    trades: [t, ...state.trades],
  });
  return null;
}

export function resetPortfolio() {
  commit(EMPTY);
}

export const getPortfolio = () => state;

export function usePortfolio() {
  return useSyncExternalStore((l) => (listeners.add(l), () => listeners.delete(l)), () => state);
}

export interface ClosedTrade {
  symbol: string;
  qty: number;
  boughtAt: string;
  soldAt: string;
  /** Average price of the shares held at the time of the sale, before fees. */
  buyPrice: number;
  sellPrice: number;
  /** Buying fees of the sold shares + selling fee. */
  fees: number;
  pnl: number;
  pnlPct: number;
}

/** Every SELL matched with what its shares cost, newest first (replayed from the transactions). */
export function closedTrades(trades: Trade[]): ClosedTrade[] {
  const open: Record<string, { qty: number; value: number; fees: number; since: string }> = {};
  const closed: ClosedTrade[] = [];
  for (const t of [...trades].reverse()) {
    if (t.side === "BUY") {
      const lot = (open[t.symbol] ??= { qty: 0, value: 0, fees: 0, since: t.time });
      lot.qty += t.qty;
      lot.value += t.qty * t.price;
      lot.fees += t.fee;
    } else if (t.side === "SELL" && open[t.symbol]) {
      const lot = open[t.symbol];
      const share = t.qty / lot.qty;
      const buyValue = lot.value * share;
      const buyFees = lot.fees * share;
      const cost = buyValue + buyFees;
      const pnl = t.qty * t.price - t.fee - cost;
      closed.unshift({
        symbol: t.symbol, qty: t.qty, boughtAt: lot.since, soldAt: t.time,
        buyPrice: buyValue / t.qty, sellPrice: t.price, fees: buyFees + t.fee, pnl, pnlPct: pnl / cost,
      });
      lot.qty -= t.qty;
      lot.value -= buyValue;
      lot.fees -= buyFees;
      if (lot.qty === 0) delete open[t.symbol];
    }
  }
  return closed;
}

/** Market value and P&L given latest prices. */
export function valuation(p: PortfolioState, prices: Record<string, number | undefined>) {
  const rows = Object.entries(p.positions).map(([symbol, pos]) => {
    const last = prices[symbol] ?? pos.cost / pos.qty;
    const value = pos.qty * last;
    return { symbol, ...pos, avg: pos.cost / pos.qty, last, value, pnl: value - pos.cost, pnlPct: value / pos.cost - 1 };
  });
  const invested = rows.reduce((a, r) => a + r.value, 0);
  const costBasis = rows.reduce((a, r) => a + r.cost, 0);
  const unrealized = rows.reduce((a, r) => a + r.pnl, 0);
  const total = p.cash + invested;
  const capital = contributions(p);
  return { rows, invested, costBasis, unrealized, total, totalPnl: total - capital, totalReturn: total / capital - 1 };
}

const tradeSession = (t: Trade) => t.session ?? t.time.slice(0, 10);

/**
 * Daily portfolio value from the first transaction onward, replaying every transaction at
 * the close of its session against historical closing prices.
 */
export function equityCurve(p: PortfolioState, closes: Record<string, Record<string, number>>, dates: string[]) {
  const txs = [...p.trades].reverse(); // oldest first
  if (!txs.length) return [];
  const start = tradeSession(txs[0]);
  let cash = STARTING_CASH;
  const qty: Record<string, number> = {};
  const lastPrice: Record<string, number> = {};
  let i = 0;
  const points: Array<{ date: string; value: number; flow: number }> = [];
  for (const d of dates.filter((x) => x >= start)) {
    let flow = 0;
    while (i < txs.length && tradeSession(txs[i]) <= d) {
      const t = txs[i++];
      if (t.side === "DEPOSIT") { cash += t.price; flow += t.price; }
      else if (t.side === "WITHDRAW") { cash -= t.price; flow -= t.price; }
      else if (t.side === "BUY") { cash -= t.qty * t.price + t.fee; qty[t.symbol] = (qty[t.symbol] ?? 0) + t.qty; }
      else { cash += t.qty * t.price - t.fee; qty[t.symbol] = (qty[t.symbol] ?? 0) - t.qty; }
    }
    let value = cash;
    for (const [s, q] of Object.entries(qty)) {
      if (closes[s]?.[d] != null) lastPrice[s] = closes[s][d];
      value += q * (lastPrice[s] ?? 0);
    }
    points.push({ date: d, value, flow });
  }
  return points;
}

/** Sharpe, drawdown, best/worst day from a value series (cash flows removed) + trade win rate. */
export function performanceStats(points: Array<{ value: number; flow: number }>, trades: Trade[]) {
  const rets: number[] = [];
  for (let k = 1; k < points.length; k++) {
    const prev = points[k - 1].value;
    if (prev > 0) rets.push((points[k].value - points[k].flow) / prev - 1);
  }
  let peak = 1, level = 1, maxDd = 0;
  for (const r of rets) {
    level *= 1 + r;
    peak = Math.max(peak, level);
    maxDd = Math.min(maxDd, level / peak - 1);
  }
  const mean = rets.reduce((a, r) => a + r, 0) / (rets.length || 1);
  const sd = Math.sqrt(rets.reduce((a, r) => a + (r - mean) ** 2, 0) / Math.max(1, rets.length - 1));
  const sells = trades.filter((t) => t.side === "SELL" && t.realized != null);
  return {
    sharpe: rets.length >= 5 && sd > 0 ? (mean / sd) * Math.sqrt(252) : null,
    maxDrawdown: rets.length ? maxDd : null,
    bestDay: rets.length ? Math.max(...rets) : null,
    worstDay: rets.length ? Math.min(...rets) : null,
    winRate: sells.length ? sells.filter((t) => (t.realized ?? 0) > 0).length / sells.length : null,
    closedTrades: sells.length,
  };
}
