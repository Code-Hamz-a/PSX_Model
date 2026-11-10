import {
  ArrowDownRight, ArrowUpRight, Bot, CalendarDays, CalendarRange, CandlestickChart, Crosshair, LogIn, Scale,
  ShieldAlert, Target, Timer,
} from "lucide-react";
import { useMemo, useState, type ReactNode } from "react";
import { Link, NavLink, useNavigate } from "react-router-dom";
import { CartesianGrid, Legend, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import {
  useModelPerformance, useMovers, usePredictions, useScreener, useSectors, useStock, useStockHistory, useTradeSetup,
} from "../api/hooks";
import type { Prediction, Range } from "../api/types";
import { TechnicalChart, type Overlay } from "../components/charts";
import { SymbolPicker } from "../components/SymbolPicker";
import { Async, Card, Change, Segmented } from "../components/ui";
import { compact, date, pct, price } from "../lib/format";
import { ema, sma } from "../lib/indicators";
import { contributions } from "../lib/portfolio";
import { useWatchlist } from "../lib/storage";
import { usePortfolioCurve, usePortfolioValuation } from "./Portfolio";

const labelClass = (l: string | null | undefined) => (l ?? "hold").toLowerCase().replace(" ", "-");
const HORIZON_NAME: Record<number, string> = { 1: "next session", 5: "1 week", 20: "1 month", 63: "3 months", 126: "6 months", 252: "12 months" };

/* ---------------- shared header ---------------- */

function TradingHeader({ title, subtitle, icon }: { title: string; subtitle: string; icon: ReactNode }) {
  const preds = usePredictions(5);
  return (
    <div style={{ display: "flex", alignItems: "center", gap: 12, flexWrap: "wrap", marginBottom: 14 }}>
      <div className="logo-mini" style={{ background: "var(--brand)", width: 42, height: 42 }}>{icon}</div>
      <div style={{ flex: 1, minWidth: 220 }}>
        <h1 className="page-title" style={{ marginBottom: 0 }}>{title}</h1>
        <div className="small muted">{subtitle}</div>
      </div>
      <div className="pill-tabs">
        {[["/trading/intraday", "Intraday Trading"], ["/trading/monthly", "Monthly Trading"], ["/trading/yearly", "Yearly Trading"]].map(([to, l]) => (
          <NavLink key={to} to={to} className={({ isActive }) => (isActive ? "on" : "")}
            style={{ border: "1px solid var(--border)", borderRadius: 8, padding: "6px 14px", fontSize: 13, color: "inherit" }}>{l}</NavLink>
        ))}
      </div>
      {preds.data && <span className="badge HOLD" style={{ padding: "6px 10px" }}><CalendarDays size={12} /> Data: {date(preds.data.as_of)}</span>}
    </div>
  );
}

function LabelPill({ label }: { label: string | null | undefined }) {
  return <span className={`label-pill ${labelClass(label)}`} style={{ minWidth: 70 }}>{label ?? "–"}</span>;
}

function ProbRing({ value, size = 40 }: { value: number | null; size?: number }) {
  const v = value ?? 0, r = size / 2 - 4, c = 2 * Math.PI * r;
  const color = v >= 0.55 ? "var(--up)" : v <= 0.45 ? "var(--down)" : "var(--warn)";
  return (
    <svg width={size} height={size} viewBox={`0 0 ${size} ${size}`}>
      <circle cx={size / 2} cy={size / 2} r={r} fill="none" stroke="var(--border)" strokeWidth="3" />
      <circle cx={size / 2} cy={size / 2} r={r} fill="none" stroke={color} strokeWidth="3" strokeLinecap="round"
        strokeDasharray={`${c * v} ${c}`} transform={`rotate(-90 ${size / 2} ${size / 2})`} />
      <text x={size / 2} y={size / 2 + 4} textAnchor="middle" fontSize={size / 4} fontWeight="700" fill="var(--text)">{Math.round(v * 100)}%</text>
    </svg>
  );
}

/* ================= INTRADAY (next session) ================= */

const TIMEFRAMES = ["1m", "5m", "15m", "30m", "1h", "4h", "1D"];

function DailyChart({ symbol }: { symbol: string }) {
  const [range, setRange] = useState<Range>("3M");
  const history = useStockHistory(symbol, "1Y");
  const stock = useStock(symbol);
  const view = useMemo(() => {
    const all = history.data ?? [];
    if (!all.length) return null;
    const closes = all.map((d) => d.close);
    const n = { "1M": 21, "3M": 63, "6M": 126, "1Y": 252, "5Y": 1260, ALL: 1e9 }[range];
    const from = Math.max(0, all.length - n);
    const cut = <T,>(a: T[]) => a.slice(from);
    const overlays: Overlay[] = [
      { name: "MA 9", values: cut(ema(closes, 9)), color: "#38bdf8" },
      { name: "MA 20", values: cut(sma(closes, 20)), color: "#f59e0b" },
      { name: "MA 50", values: cut(sma(closes, 50)), color: "#a855f7" },
    ];
    return { data: cut(all), overlays };
  }, [history.data, range]);
  const q = stock.data?.quote;
  return (
    <Card>
      <div style={{ display: "flex", alignItems: "center", gap: 12, flexWrap: "wrap", marginBottom: 8 }}>
        <div className="logo-mini">{symbol.slice(0, 4)}</div>
        <div style={{ flex: 1 }}>
          <b>{symbol}</b> <span className="small muted">{stock.data?.company_name}</span>
          <div className="small"><span style={{ fontSize: 18, fontWeight: 700 }}>{price(q?.close)}</span> <Change value={q?.change_pct} /></div>
        </div>
        <div className="seg">
          {TIMEFRAMES.map((t) => (
            <button key={t} className={t === "1D" ? "on" : ""} disabled={t !== "1D"} style={t !== "1D" ? { opacity: 0.45, cursor: "not-allowed" } : undefined}
              title={t === "1D" ? "Daily candles" : "PSX intraday (minute) data is not available to this app"}>{t}</button>
          ))}
        </div>
        <Segmented options={["1M", "3M", "6M", "1Y"] as Range[]} value={range} onChange={setRange} />
      </div>
      <div className="small" style={{ display: "flex", gap: 14, marginBottom: 4 }}>
        <span style={{ color: "#38bdf8" }}>● EMA 9</span><span style={{ color: "#f59e0b" }}>● SMA 20</span><span style={{ color: "#a855f7" }}>● SMA 50</span>
      </div>
      <Async query={history} height={340}>{() => view && <TechnicalChart data={view.data} overlays={view.overlays} volume height={340} />}</Async>
      <div className="note">Daily candles. Minute charts need PSX's intraday feed, which is not accessible to this project.</div>
    </Card>
  );
}

function OpportunitiesCard({ selected, onSelect }: { selected: string; onSelect: (s: string) => void }) {
  const [tab, setTab] = useState<"picks" | "gainers">("picks");
  const preds = usePredictions(1);
  const movers = useMovers(8);
  return (
    <Card title="Next-Session Opportunities" right={
      <div className="pill-tabs">
        <button className={tab === "picks" ? "on" : ""} onClick={() => setTab("picks")}>AI Picks</button>
        <button className={tab === "gainers" ? "on" : ""} onClick={() => setTab("gainers")}>Top Gainers</button>
      </div>}>
      <div className="small muted" style={{ marginTop: -6, marginBottom: 8 }}>Buy at the next open, sell at the next close · ranked by the next-session model</div>
      {tab === "picks" ? (
        <Async query={preds} height={220}>
          {(p) => (
            <table className="small">
              <thead><tr><th>Symbol</th><th className="num">Price</th><th className="num">Change %</th><th className="num">Volume</th><th>Action</th></tr></thead>
              <tbody>
                {p.items.slice(0, 8).map((r) => (
                  <tr key={r.symbol} className="clickable" onClick={() => onSelect(r.symbol)} style={r.symbol === selected ? { background: "var(--panel-2)" } : undefined}>
                    <td><b>{r.symbol}</b></td><td className="num">{price(r.close)}</td>
                    <td className="num"><Change value={r.change_pct} /></td><td className="num">{compact(r.volume)}</td>
                    <td><LabelPill label={r.label} /></td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </Async>
      ) : (
        <Async query={movers} height={220}>
          {(m) => (
            <table className="small">
              <thead><tr><th>Symbol</th><th className="num">Price</th><th className="num">Change %</th><th className="num">Volume</th></tr></thead>
              <tbody>
                {m.gainers.map((q) => (
                  <tr key={q.symbol} className="clickable" onClick={() => onSelect(q.symbol)}>
                    <td><b>{q.symbol}</b></td><td className="num">{price(q.close)}</td>
                    <td className="num"><Change value={q.change_pct} /></td><td className="num">{compact(q.volume)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </Async>
      )}
    </Card>
  );
}

function SetupTile({ icon: Icon, label, value, tone }: { icon: typeof Target; label: string; value: string; tone: string }) {
  return (
    <div className="sector-tile" style={{ borderColor: tone, background: "var(--panel-2)" }}>
      <Icon size={18} color={tone} />
      <div className="small muted" style={{ marginTop: 4 }}>{label}</div>
      <div style={{ fontWeight: 700 }}>{value}</div>
    </div>
  );
}

function SetupCard({ symbol }: { symbol: string }) {
  const setup = useTradeSetup(symbol);
  return (
    <Card title={`Next-Session Trade Setup · ${symbol}`}>
      <Async query={setup} height={220}>
        {(t) => (
          <>
            <div className="grid" style={{ gridTemplateColumns: "repeat(3, minmax(0, 1fr))", gap: 8 }}>
              <SetupTile icon={Crosshair} label="Pivot Point" value={price(t.pivots.pivot)} tone="var(--accent)" />
              <SetupTile icon={LogIn} label="Entry (last close)" value={price(t.setup.entry)} tone="var(--up)" />
              <SetupTile icon={ShieldAlert} label="Stop Loss" value={price(t.setup.stop_loss)} tone="var(--down)" />
              <SetupTile icon={ArrowUpRight} label="Take Profit 1" value={price(t.setup.take_profit_1)} tone="var(--up)" />
              <SetupTile icon={ArrowUpRight} label="Take Profit 2" value={price(t.setup.take_profit_2)} tone="var(--up)" />
              <SetupTile icon={Scale} label="Risk / Reward" value={t.setup.risk_reward == null ? "–" : `1 : ${t.setup.risk_reward.toFixed(2)}`} tone="var(--accent)" />
            </div>
            <div className="kv small mt">
              <div>Support S1 / S2</div><div>{price(t.pivots.s1)} / {price(t.pivots.s2)}</div>
              <div>Resistance R1 / R2</div><div>{price(t.pivots.r1)} / {price(t.pivots.r2)}</div>
              <div>ATR (14)</div><div>{price(t.atr_14)}</div>
            </div>
            <div className="note">Classic pivot points from {date(t.date)} (H {price(t.high)}, L {price(t.low)}, C {price(t.close)}); ATR fallback. Rules of thumb, not AI forecasts.</div>
          </>
        )}
      </Async>
    </Card>
  );
}

function SignalCards({ symbol }: { symbol: string }) {
  const setup = useTradeSetup(symbol);
  const s = setup.data?.signal;
  const t = setup.data;
  const action = !s ? "No signal" : s.signal === "BUY" ? "Buy / Long" : s.signal === "SELL" ? "Avoid / Sell" : "Hold / Wait";
  return (
    <div className="grid cols-3 mt">
      <Card title="Predicted Next-Session Return">
        {!s ? <div className="empty">Not among the 150 most liquid stocks: no next-session signal.</div> : (
          <>
            <div className={s.expected_return != null && s.expected_return >= 0 ? "up" : "down"} style={{ fontSize: 30, fontWeight: 700 }}>
              {pct(s.expected_return)} {s.expected_return != null && (s.expected_return >= 0 ? <ArrowUpRight /> : <ArrowDownRight />)}
            </div>
            <div className="small muted">Average open-to-close return of stocks with a similar AI score (score {Math.round(s.score ?? 0)}), out-of-sample since 2018</div>
            <div className="small mt">Rose in {pct(s.hit_rate, 0, false)} of those sessions</div>
          </>
        )}
      </Card>
      <Card title="AI Signal">
        {!s || !t ? <div className="empty">–</div> : (
          <>
            <div className={`label-pill ${labelClass(s.label)}`} style={{ fontSize: 15, padding: "8px 14px", display: "block" }}>{action} · {s.label}</div>
            <div className="grid mt" style={{ gridTemplateColumns: "repeat(4, minmax(0, 1fr))", gap: 6 }}>
              {[["Entry", t.setup.entry], ["Stop", t.setup.stop_loss], ["Target 1", t.setup.take_profit_1], ["Target 2", t.setup.take_profit_2]].map(([l, v]) => (
                <div key={l as string} className="sector-tile" style={{ padding: 6 }}><div className="small muted">{l}</div><div className="small"><b>{price(v as number)}</b></div></div>
              ))}
            </div>
            <div className="small mt">Risk / Reward: <b>{t.setup.risk_reward == null ? "–" : `1 : ${t.setup.risk_reward.toFixed(2)}`}</b></div>
          </>
        )}
      </Card>
      <Card title="Confidence Level">
        {!s || !t ? <div className="empty">–</div> : (
          <div style={{ display: "flex", gap: 14, alignItems: "center" }}>
            <ProbRing value={s.prob} size={78} />
            <div className="small">
              <div><b>Outperform probability</b></div>
              <div className="muted">Nova AI next-session model, ranked against the 150 most liquid stocks.</div>
              {t.expected_range && <div className="mt">Typical next-session range:<br /><b>{price(t.expected_range[0])} – {price(t.expected_range[1])}</b></div>}
            </div>
          </div>
        )}
      </Card>
    </div>
  );
}

export function IntradayTrading() {
  const preds = usePredictions(1);
  const [picked, setPicked] = useState<string | null>(null);
  const symbol = picked ?? preds.data?.items[0]?.symbol ?? "HBL";
  return (
    <>
      <TradingHeader title="Trading Dashboard" subtitle="Smarter decisions. Better trades. · Next-session (intraday) view" icon={<Timer size={20} />} />
      <div style={{ display: "flex", justifyContent: "flex-end", marginBottom: 8 }}><SymbolPicker onSelect={setPicked} /></div>
      <DailyChart symbol={symbol} />
      <div className="grid row-2-equal mt">
        <OpportunitiesCard selected={symbol} onSelect={setPicked} />
        <SetupCard symbol={symbol} />
      </div>
      <SignalCards symbol={symbol} />
      <div className="note">
        "Intraday" here means the next whole session: buy at its open, sell at its close. The next-session model is
        evaluated on historical data on Model Performance (horizon 1). Not investment advice.
      </div>
    </>
  );
}

/* ================= MONTHLY ================= */

function useModelAuc() {
  const perf = useModelPerformance();
  return (h: number) => {
    const list = perf.data ?? [];
    const m = list.find((x) => x.horizon === h && x.model === "ensemble") ?? list.find((x) => x.horizon === h && x.model === "lgbm");
    return m?.overall.auc ?? null;
  };
}

function PickTable({ rows, showSector = true }: { rows: Prediction[]; showSector?: boolean }) {
  const navigate = useNavigate();
  return (
    <table className="small">
      <thead>
        <tr><th>Symbol</th><th>Company</th>{showSector && <th>Sector</th>}<th>Action</th><th className="num">Target Price</th>
          <th className="num">Expected Return</th><th className="num">Confidence</th></tr>
      </thead>
      <tbody>
        {rows.map((r) => (
          <tr key={r.symbol} className="clickable" onClick={() => navigate(`/stocks/${r.symbol}`)}>
            <td><div className="logo-mini">{r.symbol.slice(0, 4)}</div></td>
            <td><b>{r.symbol}</b><div className="muted">{r.company_name}</div></td>
            {showSector && <td className="muted">{r.sector}</td>}
            <td><LabelPill label={r.label} /></td>
            <td className="num">{price(r.target)}</td>
            <td className="num"><Change value={r.exp_return} digits={1} /></td>
            <td className="num"><ProbRing value={r.prob} size={38} /></td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}

function MonthlyStats() {
  const { portfolio, v } = usePortfolioValuation();
  const { points } = usePortfolioCurve();
  const recent = points.slice(-22);
  let monthly: number | null = null;
  if (recent.length >= 2) {
    monthly = 1;
    for (let k = 1; k < recent.length; k++) monthly *= (recent[k].value - recent[k].flow) / recent[k - 1].value;
    monthly -= 1;
  }
  const items: Array<[string, string, ReactNode]> = [
    ["Total Invested", `PKR ${price(v.costBasis)}`, <span className="muted">cost of open positions</span>],
    ["Current Value", `PKR ${price(v.invested)}`, <Change value={v.costBasis ? v.invested / v.costBasis - 1 : null} />],
    ["Monthly Return", pct(monthly), <span className="muted">portfolio, last ~21 sessions</span>],
    ["Active Positions", String(v.rows.length), <span className="muted">cash PKR {compact(portfolio.cash)}</span>],
  ];
  return (
    <div className="grid row-4">
      {items.map(([l, val, sub]) => (
        <Card key={l}><div className="stat-label">{l}</div><div className="stat-value" style={{ fontSize: 18 }}>{val}</div><div className="stat-sub">{sub}</div></Card>
      ))}
    </div>
  );
}

function MonthlyPerformanceChart() {
  const { portfolio, points } = usePortfolioCurve();
  // Month-end values vs the money put in.
  const monthly = useMemo(() => {
    const byMonth = new Map<string, number>();
    for (const p of points) byMonth.set(p.date.slice(0, 7), p.value);
    return [...byMonth].map(([m, value]) => ({ month: m, "Portfolio value": Math.round(value), "Invested amount": Math.round(contributions(portfolio)) }));
  }, [points, portfolio]);
  return (
    <Card title="Monthly Portfolio Performance" right={<Link to="/portfolio" className="small">Open portfolio</Link>}>
      {monthly.length < 1 ? <div className="empty" style={{ minHeight: 220, display: "grid", placeItems: "center" }}>Place a paper trade on the Portfolio page to start tracking.</div> : (
        <ResponsiveContainer width="100%" height={230}>
          <LineChart data={monthly} margin={{ top: 10, right: 12, left: 10, bottom: 0 }}>
            <CartesianGrid stroke="var(--border)" vertical={false} />
            <XAxis dataKey="month" tick={{ fill: "var(--muted)", fontSize: 11 }} />
            <YAxis tick={{ fill: "var(--muted)", fontSize: 11 }} tickFormatter={(x: number) => compact(x)} width={56} domain={["auto", "auto"]} />
            <Tooltip contentStyle={{ background: "var(--panel)", border: "1px solid var(--border)", borderRadius: 8 }} />
            <Legend />
            <Line isAnimationActive={false} dataKey="Portfolio value" stroke="var(--up)" strokeWidth={2} />
            <Line isAnimationActive={false} dataKey="Invested amount" stroke="var(--accent)" strokeDasharray="4 3" strokeWidth={2} dot={false} />
          </LineChart>
        </ResponsiveContainer>
      )}
    </Card>
  );
}

type MonthlyTab = "picks" | "strong" | "watch" | "insights";

function MonthlyTabs() {
  const [tab, setTab] = useState<MonthlyTab>("picks");
  const preds = usePredictions(20);
  const screener = useScreener();
  const sectors = useSectors();
  const { symbols } = useWatchlist();
  const navigate = useNavigate();
  const items = preds.data?.items ?? [];
  const tabs: Array<[MonthlyTab, string]> = [["picks", "AI Top Picks (Monthly)"], ["strong", "Strong Performers"], ["watch", "Watchlist"], ["insights", "Market Insights"]];
  const strong = [...(screener.data?.items ?? [])].filter((r) => (r.traded_value_20 ?? 0) >= 1e7 && r.ret_1m != null)
    .sort((a, b) => (b.ret_1m ?? 0) - (a.ret_1m ?? 0)).slice(0, 10);
  return (
    <Card right={<Link to="/recommendations?h=20" className="small">View All →</Link>}>
      <div className="pill-tabs" style={{ marginBottom: 12, flexWrap: "wrap" }}>
        {tabs.map(([k, l]) => <button key={k} className={tab === k ? "on" : ""} onClick={() => setTab(k)}>{l}</button>)}
      </div>
      {tab === "picks" && <Async query={preds} height={260}>{() => <PickTable rows={items.slice(0, 8)} />}</Async>}
      {tab === "watch" && (
        items.filter((r) => symbols.includes(r.symbol)).length
          ? <PickTable rows={items.filter((r) => symbols.includes(r.symbol))} />
          : <div className="empty">None of your watchlist stocks are in today's liquid universe.</div>
      )}
      {tab === "strong" && (
        <table className="small">
          <thead><tr><th>Symbol</th><th>Sector</th><th className="num">Price</th><th className="num">1 Month</th><th className="num">3 Months</th><th>AI (1 month)</th></tr></thead>
          <tbody>
            {strong.map((r) => {
              const p = items.find((x) => x.symbol === r.symbol);
              return (
                <tr key={r.symbol} className="clickable" onClick={() => navigate(`/stocks/${r.symbol}`)}>
                  <td><b>{r.symbol}</b><div className="muted">{r.company_name}</div></td><td className="muted">{r.sector}</td>
                  <td className="num">{price(r.close)}</td><td className="num"><Change value={r.ret_1m} digits={1} /></td>
                  <td className="num"><Change value={r.ret_3m} digits={1} /></td><td>{p ? <LabelPill label={p.label} /> : <span className="muted">–</span>}</td>
                </tr>
              );
            })}
          </tbody>
        </table>
      )}
      {tab === "insights" && (
        <Async query={sectors} height={260}>
          {({ items: secs }) => (
            <table className="small">
              <thead><tr><th>Sector</th><th className="num">1 Month</th><th className="num">3 Months</th><th className="num">AI Buy / Sell (1 month)</th></tr></thead>
              <tbody>
                {[...secs].filter((s) => s.ret_1m != null).sort((a, b) => (b.ret_1m ?? 0) - (a.ret_1m ?? 0)).slice(0, 12).map((s) => (
                  <tr key={s.sector}>
                    <td>{s.sector}</td><td className="num"><Change value={s.ret_1m} digits={1} /></td><td className="num"><Change value={s.ret_3m} digits={1} /></td>
                    <td className="num">
                      <span className="up">{items.filter((i) => i.sector === s.sector && i.signal === "BUY").length}</span> /{" "}
                      <span className="down">{items.filter((i) => i.sector === s.sector && i.signal === "SELL").length}</span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </Async>
      )}
      <div className="note">Target = today's price × the average 1-month return that stocks with the same AI score earned out-of-sample (2018 onward). Confidence = Nova AI outperform probability.</div>
    </Card>
  );
}

function AiInvestor() {
  const preds = usePredictions(20);
  const items = preds.data?.items ?? [];
  const count = (sig: string) => {
    const m = new Map<string, number>();
    items.filter((i) => i.signal === sig).forEach((i) => m.set(i.sector ?? "Other", (m.get(i.sector ?? "Other") ?? 0) + 1));
    return [...m].sort((a, b) => b[1] - a[1]);
  };
  const buys = count("BUY"), sells = count("SELL");
  const month = preds.data ? new Date(preds.data.as_of).toLocaleDateString("en-GB", { month: "long", year: "numeric" }) : "";
  return (
    <Card>
      <div style={{ display: "flex", gap: 10, alignItems: "center" }}>
        <div className="logo-mini" style={{ background: "var(--brand)" }}><Bot size={18} /></div>
        <div style={{ flex: 1 }}><b>AI Investor</b><div className="small muted">Your monthly trading guide</div></div>
        <span className="badge BUY">Monthly analysis</span>
      </div>
      {buys.length > 0 && (
        <div className="callout mt small">
          <b>Outlook for {month}</b><br />
          Most 1-month BUY signals are in <b>{buys.slice(0, 2).map((b) => b[0]).join(" and ")}</b>
          {sells.length > 0 && <>; most SELL signals in <b>{sells[0][0]}</b></>}.
        </div>
      )}
      <div className="stat-label mt">Top Picks This Month</div>
      <table className="small">
        <tbody>
          {items.slice(0, 3).map((r) => (
            <tr key={r.symbol}><td><Link to={`/stocks/${r.symbol}`}><b>{r.symbol}</b></Link></td><td><LabelPill label={r.label} /></td>
              <td className="num"><Change value={r.exp_return} digits={1} /></td></tr>
          ))}
        </tbody>
      </table>
    </Card>
  );
}

function HorizonPicks({ h, title }: { h: number; title: string }) {
  const preds = usePredictions(h);
  const auc = useModelAuc()(h);
  return (
    <Card>
      <div style={{ display: "flex", alignItems: "center", gap: 8, marginBottom: 6 }}>
        <CalendarRange size={16} />
        <b style={{ flex: 1 }}>{title}</b>
        {auc != null && <span className="badge HOLD" title="Walk-forward AUC of this horizon's model">AUC {auc.toFixed(3)}</span>}
      </div>
      <Async query={preds} height={90}>
        {(p) => (
          <table className="small">
            <thead><tr><th>Stocks</th><th className="num">Expected Return</th></tr></thead>
            <tbody>
              {p.items.slice(0, 3).map((r) => (
                <tr key={r.symbol}><td><Link to={`/stocks/${r.symbol}`}><b>{r.symbol}</b></Link></td><td className="num"><Change value={r.exp_return} digits={1} /></td></tr>
              ))}
            </tbody>
          </table>
        )}
      </Async>
      <Link to={`/recommendations?h=${h}`} className="small" style={{ display: "block", textAlign: "center", marginTop: 8 }}>View detailed analysis</Link>
    </Card>
  );
}

export function MonthlyTrading() {
  return (
    <>
      <TradingHeader title="Monthly Trading" subtitle="AI-powered monthly analysis with buy / sell recommendations" icon={<CalendarDays size={20} />} />
      <div className="grid row-stock">
        <div className="grid" style={{ alignContent: "start" }}>
          <MonthlyStats />
          <MonthlyPerformanceChart />
          <MonthlyTabs />
        </div>
        <div className="grid" style={{ alignContent: "start" }}>
          <AiInvestor />
          <HorizonPicks h={63} title="Next 3 Months" />
          <HorizonPicks h={126} title="Next 6 Months" />
          <HorizonPicks h={252} title="Next 12 Months" />
        </div>
      </div>
      <div className="note">Expected returns are historical averages for the AI-score band, not promises. AUC badges show how well each horizon's model ranked stocks out-of-sample (0.5 = coin flip).</div>
    </>
  );
}

/* ================= YEARLY ================= */

export function YearlyTrading() {
  const [h, setH] = useState(252);
  const preds = usePredictions(h);
  const perf = useModelPerformance();
  const m = (perf.data ?? []).find((x) => x.horizon === h && x.model === "lgbm");
  return (
    <>
      <TradingHeader title="Yearly Trading" subtitle="Long-term picks from the 6- and 12-month models" icon={<CandlestickChart size={20} />} />
      <div className="grid row-stock">
        <Card title="Long-term AI Picks" right={<Segmented options={[252, 126, 63]} value={h} onChange={setH} format={(x) => HORIZON_NAME[x]} />}>
          <Async query={preds} height={400}>{(p) => <PickTable rows={p.items.slice(0, 15)} />}</Async>
          <div className="note">Target = today's price × the average {HORIZON_NAME[h]} return of stocks with the same AI score, out-of-sample since 2018.</div>
        </Card>
        <div className="grid" style={{ alignContent: "start" }}>
          <Card title={`How reliable is the ${HORIZON_NAME[h]} model?`}>
            {!m ? <div className="empty">Model results not available.</div> : (
              <>
                <div className="kv small">
                  <div>AUC (out-of-sample)</div><div>{m.overall.auc.toFixed(3)}</div>
                  <div>Rank IC</div><div>{m.overall.rank_ic.toFixed(3)}</div>
                  <div>Top-10% hit rate</div><div>{pct(m.overall.top_decile_hit_rate, 1, false)}</div>
                  <div>Test years</div><div>{m.folds.length}</div>
                </div>
                <div className="note">Long horizons have few independent periods (one per year), so these numbers are less certain than for the 1-week model.</div>
                <Link to="/model" className="small">Full model performance →</Link>
              </>
            )}
          </Card>
          <AiInvestor />
        </div>
      </div>
    </>
  );
}
