import {
  ArrowDownToLine, ArrowUpFromLine, CircleDollarSign, Download, Landmark, PieChart as PieIcon, PiggyBank, RotateCcw,
  ShoppingCart, TrendingUp, Wallet, type LucideIcon,
} from "lucide-react";
import { useMemo, useState, type ReactNode } from "react";
import { Link } from "react-router-dom";
import { useHistories, useScreener } from "../api/hooks";
import type { Range } from "../api/types";
import { AreaChart } from "../components/charts";
import { SymbolPicker } from "../components/SymbolPicker";
import { Card, Change, Segmented, SignalBadge } from "../components/ui";
import { Donut } from "../components/widgets";
import { compact, pct, price, signed, trendClass } from "../lib/format";
import {
  FEE_RATE, STARTING_CASH, contributions, equityCurve, moveCash, performanceStats, resetPortfolio, trade,
  usePortfolio, valuation, type PortfolioState,
} from "../lib/portfolio";

const ALLOC_COLORS = ["#22c55e", "#3b82f6", "#f59e0b", "#a855f7", "#14b8a6", "#ef4444", "#eab308", "#64748b"];

export function usePortfolioValuation() {
  const portfolio = usePortfolio();
  const screener = useScreener();
  const prices = useMemo(
    () => Object.fromEntries((screener.data?.items ?? []).map((r) => [r.symbol, r.close])),
    [screener.data],
  );
  return { portfolio, screener, v: valuation(portfolio, prices) };
}

/* ---------------- summary cards ---------------- */

export function StatCard({ icon: Icon, label, value, sub }: { icon: LucideIcon; label: string; value: string; sub?: ReactNode }) {
  return (
    <Card>
      <div className="stat-tile">
        <Icon size={20} />
        <div>
          <div className="stat-label">{label}</div>
          <div className="stat-value" style={{ fontSize: 18 }}>{value}</div>
          {sub && <div className="stat-sub">{sub}</div>}
        </div>
      </div>
    </Card>
  );
}

function SummaryCards() {
  const { portfolio, screener, v } = usePortfolioValuation();
  const change = Object.fromEntries((screener.data?.items ?? []).map((r) => [r.symbol, r.change_pct ?? 0]));
  const todayPnl = v.rows.reduce((a, r) => a + r.value * ((change[r.symbol] ?? 0) / (1 + (change[r.symbol] ?? 0))), 0);
  const prevTotal = v.total - todayPnl;
  return (
    <div className="grid" style={{ gridTemplateColumns: "repeat(auto-fit, minmax(190px, 1fr))" }}>
      <StatCard icon={Wallet} label="Total Value" value={`PKR ${price(v.total)}`} />
      <StatCard icon={TrendingUp} label="Today's P/L" value={signed(todayPnl)}
        sub={<Change value={prevTotal ? todayPnl / prevTotal : null} />} />
      <StatCard icon={Landmark} label="Total Return" value={signed(v.totalPnl)} sub={<Change value={v.totalReturn} />} />
      <StatCard icon={PiggyBank} label="Available Cash" value={`PKR ${price(portfolio.cash)}`} />
      <StatCard icon={PieIcon} label="Total Investment" value={`PKR ${price(v.costBasis)}`}
        sub={<span className="muted">market value {compact(v.invested)}</span>} />
    </div>
  );
}

/* ---------------- performance chart ---------------- */

const RANGE_DAYS: Partial<Record<Range, number>> = { "1M": 31, "3M": 92, "6M": 183, "1Y": 366 };

/** Daily portfolio value since the first trade (official closes) and its statistics. */
export function usePortfolioCurve() {
  const portfolio = usePortfolio();
  const symbols = useMemo(
    () => [...new Set(portfolio.trades.filter((t) => t.side === "BUY" || t.side === "SELL").map((t) => t.symbol))],
    [portfolio.trades],
  );
  const histories = useHistories(symbols);
  const loading = histories.some((h) => h.isLoading);

  const { points, stats } = useMemo(() => {
    const closes: Record<string, Record<string, number>> = {};
    const dates = new Set<string>();
    symbols.forEach((s, i) => {
      closes[s] = {};
      for (const c of histories[i]?.data ?? []) {
        closes[s][c.date] = c.close;
        dates.add(c.date);
      }
    });
    const pts = equityCurve(portfolio, closes, [...dates].sort());
    return { points: pts, stats: performanceStats(pts, portfolio.trades) };
  }, [portfolio, symbols, histories.map((h) => h.dataUpdatedAt).join()]);
  return { portfolio, points, stats, loading };
}

function PerformanceCard() {
  const [range, setRange] = useState<Range>("1Y");
  const { points, stats, loading } = usePortfolioCurve();

  const days = RANGE_DAYS[range];
  const cutoff = days ? new Date(Date.now() - days * 864e5).toISOString().slice(0, 10) : "";
  const shown = points.filter((p) => p.date >= cutoff).map((p) => ({ date: p.date, value: p.value }));

  const statItems: Array<[string, ReactNode]> = [
    ["Sharpe Ratio", stats.sharpe == null ? "–" : stats.sharpe.toFixed(2)],
    ["Max Drawdown", stats.maxDrawdown == null ? "–" : <span className="down">{pct(stats.maxDrawdown)}</span>],
    ["Win Rate", stats.winRate == null ? "–" : `${(stats.winRate * 100).toFixed(1)}% (${stats.closedTrades} sells)`],
    ["Best Day", <Change value={stats.bestDay} />],
    ["Worst Day", <Change value={stats.worstDay} />],
  ];
  return (
    <Card title="Portfolio Performance" right={<Segmented options={["1M", "3M", "6M", "1Y"] as Range[]} value={range} onChange={setRange} />}>
      {loading ? <div className="skeleton" style={{ height: 360 }} /> : shown.length < 2 ? (
        <div className="empty" style={{ minHeight: 360, display: "grid", placeItems: "center" }}>
          The chart starts after your first trade and grows with each trading day.
        </div>
      ) : <AreaChart data={shown} height={360} precision={0} />}
      <div className="grid" style={{ gridTemplateColumns: "repeat(5, minmax(0, 1fr))", marginTop: 12 }}>
        {statItems.map(([k, val]) => (
          <div key={k}><div className="small muted">{k}</div><div style={{ fontWeight: 600 }}>{val}</div></div>
        ))}
      </div>
      <div className="note">Valued at each day's official close. Dividends received are not added to cash.</div>
    </Card>
  );
}

/* ---------------- allocation & actions ---------------- */

function AllocationCard() {
  const { portfolio, screener, v } = usePortfolioValuation();
  const sectorOf = Object.fromEntries((screener.data?.items ?? []).map((r) => [r.symbol, r.sector]));
  const bySector = new Map<string, number>();
  for (const r of v.rows) bySector.set(sectorOf[r.symbol] ?? "Other", (bySector.get(sectorOf[r.symbol] ?? "Other") ?? 0) + r.value);
  const parts = [...bySector].sort((a, b) => b[1] - a[1]).map(([label, value], i) => ({ label, value, color: ALLOC_COLORS[i % ALLOC_COLORS.length] }));
  parts.push({ label: "Cash", value: portfolio.cash, color: "#94a3b8" });
  return (
    <Card title="Asset Allocation">
      <div style={{ display: "flex", gap: 12, alignItems: "center" }}>
        <Donut parts={parts} center={`${parts.length - 1}`} sub="sectors" />
        <div className="small" style={{ flex: 1, minWidth: 0 }}>
          {parts.map((p) => (
            <div key={p.label} style={{ display: "flex", justifyContent: "space-between", gap: 6, padding: "3px 0" }}>
              <span style={{ overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}><span style={{ color: p.color }}>●</span> {p.label}</span>
              <span>{((p.value / v.total) * 100).toFixed(2)}%</span>
            </div>
          ))}
        </div>
      </div>
    </Card>
  );
}

type Action = "trade" | "deposit" | "withdraw" | null;

function TradeForm({ session }: { session?: string }) {
  const { screener } = usePortfolioValuation();
  const [symbol, setSymbol] = useState("");
  const [qty, setQty] = useState("100");
  const [msg, setMsg] = useState<{ ok: boolean; text: string } | null>(null);
  const row = screener.data?.items.find((r) => r.symbol === symbol);
  const submit = (side: "BUY" | "SELL") => {
    if (!row) return setMsg({ ok: false, text: "Pick a stock first." });
    const err = trade(row.symbol, side, Number(qty), row.close, session);
    setMsg(err ? { ok: false, text: err } : { ok: true, text: `${side === "BUY" ? "Bought" : "Sold"} ${qty} ${row.symbol} @ ${price(row.close)}` });
  };
  const n = Number(qty) || 0;
  return (
    <div className="callout mt">
      <div style={{ display: "flex", gap: 8, flexWrap: "wrap", alignItems: "center" }}>
        <SymbolPicker placeholder="Search stock…" onSelect={(s) => { setSymbol(s); setMsg(null); }} />
        {row && <span className="small"><b>{row.symbol}</b> {price(row.close)} <Change value={row.change_pct} /> {row.signal_5 && <SignalBadge signal={row.signal_5} />}</span>}
      </div>
      <div style={{ display: "flex", gap: 8, alignItems: "center", marginTop: 10, flexWrap: "wrap" }}>
        <input className="input" type="number" min={1} step={1} value={qty} onChange={(e) => setQty(e.target.value)} style={{ width: 100 }} />
        <button className="input" style={{ background: "var(--up)", color: "white", border: 0 }} onClick={() => submit("BUY")}>Buy</button>
        <button className="input" style={{ background: "var(--down)", color: "white", border: 0 }} onClick={() => submit("SELL")}>Sell</button>
        {row && <span className="small muted">≈ {price(n * row.close)} + {price(n * row.close * FEE_RATE)} fees</span>}
      </div>
      {msg && <div className={`small ${msg.ok ? "up" : "down"}`} style={{ marginTop: 8 }}>{msg.text}</div>}
      <div className="note">Fills at the latest official close, {(FEE_RATE * 100).toFixed(2)}% fees per side. Practice only.</div>
    </div>
  );
}

function CashForm({ side, session }: { side: "DEPOSIT" | "WITHDRAW"; session?: string }) {
  const [amount, setAmount] = useState("100000");
  const [msg, setMsg] = useState<{ ok: boolean; text: string } | null>(null);
  const submit = () => {
    const err = moveCash(side, Number(amount), session);
    setMsg(err ? { ok: false, text: err } : { ok: true, text: `${side === "DEPOSIT" ? "Deposited" : "Withdrew"} PKR ${price(Number(amount))}` });
  };
  return (
    <div className="callout mt">
      <div style={{ display: "flex", gap: 8, alignItems: "center" }}>
        <input className="input" type="number" min={1} value={amount} onChange={(e) => setAmount(e.target.value)} style={{ width: 140 }} />
        <button className="input" onClick={submit}>{side === "DEPOSIT" ? "Deposit" : "Withdraw"} virtual cash</button>
      </div>
      {msg && <div className={`small ${msg.ok ? "up" : "down"}`} style={{ marginTop: 8 }}>{msg.text}</div>}
    </div>
  );
}

function exportCsv(p: PortfolioState, v: ReturnType<typeof valuation>) {
  const lines = [
    "Holdings", "Symbol,Shares,Avg cost,Last price,Market value,P/L,P/L %",
    ...v.rows.map((r) => [r.symbol, r.qty, r.avg.toFixed(2), r.last.toFixed(2), r.value.toFixed(2), r.pnl.toFixed(2), (r.pnlPct * 100).toFixed(2)].join(",")),
    `Cash,,,,${p.cash.toFixed(2)},,`, `Total,,,,${v.total.toFixed(2)},${v.totalPnl.toFixed(2)},${(v.totalReturn * 100).toFixed(2)}`,
    "", "Transactions", "Time,Session,Type,Symbol,Shares,Price,Fee,Realized P/L",
    ...p.trades.map((t) => [t.time, t.session ?? "", t.side, t.symbol, t.qty, t.price, t.fee.toFixed(2), t.realized?.toFixed(2) ?? ""].join(",")),
  ];
  const url = URL.createObjectURL(new Blob([lines.join("\n")], { type: "text/csv" }));
  const a = Object.assign(document.createElement("a"), { href: url, download: `psx-ai-portfolio-${new Date().toISOString().slice(0, 10)}.csv` });
  a.click();
  URL.revokeObjectURL(url);
}

function ActionsCard() {
  const { portfolio, screener, v } = usePortfolioValuation();
  const [action, setAction] = useState<Action>("trade");
  const session = screener.data?.as_of;
  const buttons: Array<[Action | "export" | "reset", string, LucideIcon]> = [
    ["trade", "Buy / Sell", ShoppingCart], ["deposit", "Deposit Cash", ArrowDownToLine],
    ["withdraw", "Withdraw Cash", ArrowUpFromLine], ["export", "Export Report", Download], ["reset", "Reset", RotateCcw],
  ];
  const click = (k: Action | "export" | "reset") => {
    if (k === "export") return exportCsv(portfolio, v);
    if (k === "reset") return confirm("Reset the virtual portfolio to PKR 1,000,000 cash?") && resetPortfolio();
    setAction(action === k ? null : k);
  };
  return (
    <Card title="Portfolio Actions">
      <div className="grid" style={{ gridTemplateColumns: "repeat(5, minmax(0, 1fr))", gap: 8 }}>
        {buttons.map(([k, label, Icon]) => (
          <button key={k} className={`sector-tile${action === k ? " chip on" : ""}`} onClick={() => click(k)}>
            <Icon size={18} /><div className="small" style={{ marginTop: 4 }}>{label}</div>
          </button>
        ))}
      </div>
      {action === "trade" && <TradeForm session={session} />}
      {(action === "deposit" || action === "withdraw") && <CashForm side={action === "deposit" ? "DEPOSIT" : "WITHDRAW"} session={session} />}
    </Card>
  );
}

/* ---------------- tables ---------------- */

function Holdings() {
  const { portfolio, screener, v } = usePortfolioValuation();
  const signals = Object.fromEntries((screener.data?.items ?? []).map((r) => [r.symbol, r.signal_5]));
  const w = (x: number) => (v.total ? `${((x / v.total) * 100).toFixed(2)}%` : "–");
  return (
    <Card title={`Holdings (${v.rows.length})`}>
      <div style={{ overflowX: "auto" }}>
        <table>
          <thead>
            <tr>
              <th>Company</th><th className="num">Shares</th><th className="num">Avg. Price PKR</th><th className="num">Current Price</th>
              <th className="num">Total Value</th><th className="num">P/L (PKR)</th><th className="num">P/L (%)</th>
              <th className="num">Weightage</th><th className="num">AI 5d</th>
            </tr>
          </thead>
          <tbody>
            {v.rows.map((r) => (
              <tr key={r.symbol}>
                <td><Link to={`/stocks/${r.symbol}`}><b>{r.symbol}</b></Link></td>
                <td className="num">{r.qty.toLocaleString()}</td>
                <td className="num">{price(r.avg)}</td>
                <td className="num">{price(r.last)}</td>
                <td className="num">{price(r.value)}</td>
                <td className={`num ${trendClass(r.pnl)}`}>{signed(r.pnl)}</td>
                <td className="num"><Change value={r.pnlPct} /></td>
                <td className="num">{w(r.value)}</td>
                <td className="num">{signals[r.symbol] ? <SignalBadge signal={signals[r.symbol]!} /> : "–"}</td>
              </tr>
            ))}
            <tr>
              <td><b>Cash</b></td><td /><td /><td />
              <td className="num">{price(portfolio.cash)}</td><td /><td /><td className="num">{w(portfolio.cash)}</td><td />
            </tr>
            <tr style={{ fontWeight: 700 }}>
              <td>Total</td><td /><td /><td />
              <td className="num">{price(v.total)}</td>
              <td className={`num ${trendClass(v.totalPnl)}`}>{signed(v.totalPnl)}</td>
              <td className="num"><Change value={v.totalReturn} /></td><td className="num">100%</td><td />
            </tr>
          </tbody>
        </table>
      </div>
      <div className="note">P/L includes realized P/L of {signed(portfolio.realized)} and buying/selling fees. Return is measured on the PKR {price(contributions(portfolio))} put in.</div>
    </Card>
  );
}

function Transactions() {
  const portfolio = usePortfolio();
  const [all, setAll] = useState(false);
  const rows = all ? portfolio.trades : portfolio.trades.slice(0, 8);
  const badge = (side: string) => (side === "BUY" ? "BUY" : side === "SELL" ? "SELL" : "HOLD") as "BUY" | "SELL" | "HOLD";
  return (
    <Card title="Recent Transactions" right={portfolio.trades.length > 8 &&
      <button className="input small" onClick={() => setAll(!all)}>{all ? "Show less" : "View All Transactions"}</button>}>
      {!rows.length ? <div className="empty">No transactions yet. Use Buy / Sell above.</div> : (
        <table>
          <thead>
            <tr><th>Date</th><th>Type</th><th>Company</th><th className="num">Shares</th><th className="num">Price PKR</th><th className="num">Amount PKR</th><th>Status</th></tr>
          </thead>
          <tbody>
            {rows.map((t, i) => (
              <tr key={`${t.time}-${i}`}>
                <td className="small muted">{new Date(t.time).toLocaleString()}</td>
                <td><span className={`badge ${badge(t.side)}`}>{t.side}</span></td>
                <td>{t.symbol === "CASH" ? <span className="muted">Cash</span> : <b>{t.symbol}</b>}</td>
                <td className="num">{t.symbol === "CASH" ? "–" : t.qty.toLocaleString()}</td>
                <td className="num">{t.symbol === "CASH" ? "–" : price(t.price)}</td>
                <td className="num">{price(t.qty * t.price)}</td>
                <td><span className="badge BUY">Completed</span></td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </Card>
  );
}

export function PortfolioSummary() {
  const { v, portfolio } = usePortfolioValuation();
  return (
    <div className="kv">
      <div>Total value</div><div><b>{price(v.total)}</b> PKR</div>
      <div>Total return</div><div><Change value={v.totalReturn} /></div>
      <div>Cash</div><div>{price(portfolio.cash)}</div>
      <div>Invested (market value)</div><div>{price(v.invested)}</div>
      <div>Unrealized P&amp;L</div><div className={trendClass(v.unrealized)}>{signed(v.unrealized)}</div>
      <div>Realized P&amp;L</div><div className={trendClass(portfolio.realized)}>{signed(portfolio.realized)}</div>
    </div>
  );
}

export function Portfolio() {
  const portfolio = usePortfolio();
  return (
    <>
      <div style={{ marginBottom: 14 }}>
        <h1 className="page-title">My Virtual Portfolio</h1>
        <div className="page-sub" style={{ marginBottom: 0 }}>
          Start balance: PKR {price(STARTING_CASH)}
          {contributions(portfolio) !== STARTING_CASH && <> · net deposits PKR {price(contributions(portfolio) - STARTING_CASH)}</>}
          {" "}<span className="badge BUY">Virtual</span> <CircleDollarSign size={12} className="muted" /> Saved in this browser
        </div>
      </div>
      <SummaryCards />
      <div className="grid row-stock mt">
        <PerformanceCard />
        <div className="grid" style={{ alignContent: "start" }}>
          <AllocationCard />
          <ActionsCard />
        </div>
      </div>
      <div className="mt"><Holdings /></div>
      <div className="mt"><Transactions /></div>
    </>
  );
}
