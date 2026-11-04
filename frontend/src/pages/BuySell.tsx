import { Landmark, PiggyBank, Target, TrendingUp } from "lucide-react";
import { useEffect, useMemo, useState } from "react";
import { Link } from "react-router-dom";
import { SymbolPicker } from "../components/SymbolPicker";
import { Card, Change, Segmented, SignalBadge } from "../components/ui";
import { date, price, signed, trendClass } from "../lib/format";
import { FEE_RATE, closedTrades, trade } from "../lib/portfolio";
import { usePrefs } from "../lib/stores";
import { StatCard, usePortfolioValuation } from "./Portfolio";

type Side = "BUY" | "SELL";

interface Order {
  symbol: string;
  side: Side;
  qty: string;
}

/* ---------------- order ticket ---------------- */

function OrderTicket({ order, onChange }: { order: Order; onChange: (o: Order) => void }) {
  const { portfolio, screener } = usePortfolioValuation();
  const prefs = usePrefs();
  const [msg, setMsg] = useState<{ ok: boolean; text: string } | null>(null);
  const { symbol, side, qty } = order;
  const row = screener.data?.items.find((r) => r.symbol === symbol);
  const pos = portfolio.positions[symbol];
  useEffect(() => setMsg(null), [symbol, side]);

  const n = Number(qty) || 0;
  const value = row ? n * row.close : 0;
  const fee = value * FEE_RATE;
  const avgCost = pos ? pos.cost / pos.qty : 0;

  const submit = () => {
    if (!symbol) return setMsg({ ok: false, text: "Pick a stock first." });
    if (!row) return setMsg({ ok: false, text: `No latest price for ${symbol}.` });
    const verb = side === "BUY" ? "Buy" : "Sell";
    if (prefs.confirmOrders && !confirm(`${verb} ${qty} ${row.symbol} @ ${price(row.close)}?`)) return;
    const err = trade(row.symbol, side, Number(qty), row.close, screener.data?.as_of);
    setMsg(err ? { ok: false, text: err } : { ok: true, text: `${side === "BUY" ? "Bought" : "Sold"} ${qty} ${row.symbol} @ ${price(row.close)}` });
  };

  return (
    <Card title="Place Order">
      <Segmented<Side> options={["BUY", "SELL"]} value={side} onChange={(s) => onChange({ ...order, side: s })}
        format={(s) => (s === "BUY" ? "Buy" : "Sell")} />
      <div style={{ marginTop: 12 }}>
        <SymbolPicker placeholder="Search stock…" onSelect={(s) => onChange({ ...order, symbol: s })} />
      </div>
      {symbol && (
        <div className="small" style={{ marginTop: 10 }}>
          <b>{symbol}</b>{row && <> {price(row.close)} <Change value={row.change_pct} /> {row.signal_5 && <SignalBadge signal={row.signal_5} />}</>}
          <div className="muted" style={{ marginTop: 4 }}>
            {pos ? `You hold ${pos.qty.toLocaleString()} shares, average cost ${price(avgCost)}` : "You hold no shares of this stock"}
          </div>
        </div>
      )}
      <div style={{ display: "flex", gap: 8, alignItems: "center", marginTop: 12 }}>
        <input className="input" type="number" min={1} step={1} value={qty} aria-label="Shares"
          onChange={(e) => onChange({ ...order, qty: e.target.value })} style={{ width: 110 }} />
        <span className="small muted">shares</span>
        {side === "SELL" && pos && (
          <button className="input small" onClick={() => onChange({ ...order, qty: String(pos.qty) })}>All</button>
        )}
      </div>
      {row && (
        <div className="kv small" style={{ marginTop: 12 }}>
          <div>Amount</div><div>{price(value)}</div>
          <div>Fees ({(FEE_RATE * 100).toFixed(2)}%)</div><div>{price(fee)}</div>
          <div>{side === "BUY" ? "You pay" : "You receive"}</div><div><b>{price(side === "BUY" ? value + fee : value - fee)}</b></div>
          {side === "SELL" && pos && (
            <><div>Estimated P/L</div><div className={trendClass(value - fee - n * avgCost)}>{signed(value - fee - n * avgCost)}</div></>
          )}
        </div>
      )}
      <button className="input" onClick={submit}
        style={{ width: "100%", marginTop: 12, background: side === "BUY" ? "var(--up)" : "var(--down)", color: "white", border: 0 }}>
        {side === "BUY" ? "Buy" : "Sell"}{symbol && ` ${symbol}`}
      </button>
      {msg && <div className={`small ${msg.ok ? "up" : "down"}`} style={{ marginTop: 8 }}>{msg.text}</div>}
      <div className="note">Fills at the official close of {screener.data ? date(screener.data.as_of) : "the latest session"}, not a live price. Practice only: no real order is placed.</div>
    </Card>
  );
}

/* ---------------- tables ---------------- */

function OpenPositions({ onSell }: { onSell: (symbol: string, qty: number) => void }) {
  const { v } = usePortfolioValuation();
  return (
    <Card title={`Open Positions (${v.rows.length})`}>
      {!v.rows.length ? <div className="empty">No open positions. Buy a stock to start.</div> : (
        <div style={{ overflowX: "auto" }}>
          <table>
            <thead>
              <tr>
                <th>Company</th><th className="num">Shares</th><th className="num">Avg. Cost</th><th className="num">Current Price</th>
                <th className="num">P/L (PKR)</th><th className="num">P/L (%)</th><th />
              </tr>
            </thead>
            <tbody>
              {v.rows.map((r) => (
                <tr key={r.symbol}>
                  <td><Link to={`/stocks/${r.symbol}`}><b>{r.symbol}</b></Link></td>
                  <td className="num">{r.qty.toLocaleString()}</td>
                  <td className="num">{price(r.avg)}</td>
                  <td className="num">{price(r.last)}</td>
                  <td className={`num ${trendClass(r.pnl)}`}>{signed(r.pnl)}</td>
                  <td className="num"><Change value={r.pnlPct} /></td>
                  <td className="num">
                    <button className="input small" style={{ background: "var(--down)", color: "white", border: 0 }}
                      onClick={() => onSell(r.symbol, r.qty)}>Sell</button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      <div className="note">Average cost includes buying fees. P/L is what you would make at the current price, before the selling fee.</div>
    </Card>
  );
}

function TradeHistory() {
  const { portfolio } = usePortfolioValuation();
  const rows = useMemo(() => closedTrades(portfolio.trades), [portfolio.trades]);
  const total = rows.reduce((a, r) => a + r.pnl, 0);
  return (
    <Card title={`Trade History (${rows.length})`}>
      {!rows.length ? <div className="empty">No completed trades yet. Each sale will appear here with its buy price, sell price and profit or loss.</div> : (
        <div style={{ overflowX: "auto" }}>
          <table>
            <thead>
              <tr>
                <th>Company</th><th className="num">Shares</th><th>Bought On</th><th className="num">Buy Price</th>
                <th>Sold On</th><th className="num">Sell Price</th><th className="num">Fees</th>
                <th className="num">P/L (PKR)</th><th className="num">P/L (%)</th><th>Result</th>
              </tr>
            </thead>
            <tbody>
              {rows.map((r) => (
                <tr key={`${r.soldAt}-${r.symbol}`}>
                  <td><Link to={`/stocks/${r.symbol}`}><b>{r.symbol}</b></Link></td>
                  <td className="num">{r.qty.toLocaleString()}</td>
                  <td className="small muted">{date(r.boughtAt)}</td>
                  <td className="num">{price(r.buyPrice)}</td>
                  <td className="small muted">{date(r.soldAt)}</td>
                  <td className="num">{price(r.sellPrice)}</td>
                  <td className="num">{price(r.fees)}</td>
                  <td className={`num ${trendClass(r.pnl)}`}>{signed(r.pnl)}</td>
                  <td className="num"><Change value={r.pnlPct} /></td>
                  <td><span className={`badge ${r.pnl > 0 ? "BUY" : r.pnl < 0 ? "SELL" : "HOLD"}`}>{r.pnl > 0 ? "Profit" : r.pnl < 0 ? "Loss" : "Flat"}</span></td>
                </tr>
              ))}
              <tr style={{ fontWeight: 700 }}>
                <td>Total</td><td /><td /><td /><td /><td /><td />
                <td className={`num ${trendClass(total)}`}>{signed(total)}</td><td /><td />
              </tr>
            </tbody>
          </table>
        </div>
      )}
      <div className="note">If you bought a stock more than once, Buy Price is the average price and Bought On is the first purchase. P/L is after buying and selling fees.</div>
    </Card>
  );
}

/* ---------------- page ---------------- */

export function BuySell() {
  const { portfolio, v } = usePortfolioValuation();
  const [order, setOrder] = useState<Order>({ symbol: "", side: "BUY", qty: "100" });
  const closed = useMemo(() => closedTrades(portfolio.trades), [portfolio.trades]);
  const wins = closed.filter((t) => t.pnl > 0).length;

  const sell = (symbol: string, qty: number) => {
    setOrder({ symbol, side: "SELL", qty: String(qty) });
    document.getElementById("order-ticket")?.scrollIntoView({ block: "nearest", behavior: "smooth" });
  };

  return (
    <>
      <div style={{ marginBottom: 14 }}>
        <h1 className="page-title">Buy &amp; Sell</h1>
        <div className="page-sub" style={{ marginBottom: 0 }}>
          Practice trading with your <Link to="/portfolio">virtual portfolio</Link> cash <span className="badge BUY">Virtual</span>
        </div>
      </div>
      <div className="grid" style={{ gridTemplateColumns: "repeat(auto-fit, minmax(190px, 1fr))" }}>
        <StatCard icon={PiggyBank} label="Available Cash" value={`PKR ${price(portfolio.cash)}`} />
        <StatCard icon={TrendingUp} label="Open P/L" value={signed(v.unrealized)} sub={<span className="muted">{v.rows.length} open {v.rows.length === 1 ? "position" : "positions"}</span>} />
        <StatCard icon={Landmark} label="Realized P/L" value={signed(portfolio.realized)} sub={<span className="muted">from {closed.length} {closed.length === 1 ? "sale" : "sales"}</span>} />
        <StatCard icon={Target} label="Profitable Sales" value={closed.length ? `${wins} of ${closed.length}` : "–"} />
      </div>
      <div className="grid row-stock mt">
        <OpenPositions onSell={sell} />
        <div id="order-ticket"><OrderTicket order={order} onChange={setOrder} /></div>
      </div>
      <div className="mt"><TradeHistory /></div>
    </>
  );
}
