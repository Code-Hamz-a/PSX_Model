import { Activity, ArrowDownRight, ArrowUpRight, Minus, Star } from "lucide-react";
import { type ReactNode, useMemo, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import { Bar, Cell, ComposedChart, Line, ReferenceLine, ResponsiveContainer, YAxis } from "recharts";
import { useStock, useStockHistory, useTradeSetup } from "../api/hooks";
import type { Range } from "../api/types";
import { TechnicalChart, type Overlay } from "../components/charts";
import { SymbolPicker } from "../components/SymbolPicker";
import { Async, Card, Change } from "../components/ui";
import { price, signed } from "../lib/format";
import { adx, bollinger, macd, rsi, type Series, sma, stochastic } from "../lib/indicators";
import { useWatchlist } from "../lib/storage";
import { PageHeader } from "./Settings";

const RANGE_SESSIONS: Record<string, number> = { "1M": 21, "3M": 63, "6M": 126, "1Y": 252, "2Y": 504, "5Y": 1260 };
const OVERLAYS = {
  ma9: { label: "MA 9", color: "#38bdf8", n: 9 },
  ma20: { label: "MA 20", color: "#f59e0b", n: 20 },
  ma50: { label: "MA 50", color: "#a855f7", n: 50 },
  ma200: { label: "MA 200", color: "#ef4444", n: 200 },
  bb: { label: "Bollinger", color: "#94a3b8", n: 20 },
} as const;
type OverlayKey = keyof typeof OVERLAYS;
const MINI_SESSIONS = 90;

const last = (s: Series) => s[s.length - 1] ?? null;
type Tone = "up" | "down" | "warn" | "info";

export function TechnicalAnalysis() {
  const { symbol = "OGDC" } = useParams();
  const sym = symbol.toUpperCase();
  const navigate = useNavigate();
  const [range, setRange] = useState("6M");
  const [shown, setShown] = useState<OverlayKey[]>(["ma9", "ma20", "ma50"]);
  const history = useStockHistory(sym, "5Y" as Range);
  const stock = useStock(sym);
  const setup = useTradeSetup(sym);
  const { has, toggle } = useWatchlist();

  const view = useMemo(() => {
    const all = history.data ?? [];
    if (all.length < 30) return null;
    const close = all.map((d) => d.close);
    const high = all.map((d) => d.high ?? d.close), low = all.map((d) => d.low ?? d.close);
    const mas = Object.fromEntries((Object.keys(OVERLAYS) as OverlayKey[]).map((k) => [k, sma(close, OVERLAYS[k].n)])) as Record<OverlayKey, Series>;
    const bb = bollinger(close);
    const ind = { rsi: rsi(close), macd: macd(close), stoch: stochastic(high, low, close), adx: adx(high, low, close) };
    const from = Math.max(0, all.length - RANGE_SESSIONS[range]);
    const cut = <T,>(a: T[]) => a.slice(from);
    const overlays: Overlay[] = shown.flatMap((k): Overlay[] => k === "bb"
      ? [{ name: "BB upper", values: cut(bb.upper), color: OVERLAYS.bb.color, dashed: true },
         { name: "BB lower", values: cut(bb.lower), color: OVERLAYS.bb.color, dashed: true }]
      : [{ name: OVERLAYS[k].label, values: cut(mas[k]), color: OVERLAYS[k].color }]);

    const c = close[close.length - 1];
    const s50 = last(mas.ma50), s200 = last(mas.ma200), r = last(ind.rsi);
    const ml = last(ind.macd.line), ms = last(ind.macd.signal), k = last(ind.stoch.k), d = last(ind.stoch.d), a = last(ind.adx);
    const votes = [
      s50 != null ? (c > s50 ? 1 : -1) : 0,
      s200 != null ? (c > s200 ? 1 : -1) : 0,
      s50 != null && s200 != null ? (s50 > s200 ? 1 : -1) : 0,
      ml != null && ms != null ? (ml > ms ? 1 : -1) : 0,
      r == null ? 0 : r < 30 ? 1 : r > 70 ? -1 : r >= 50 ? 1 : -1,
      k != null && d != null ? (k > d ? 1 : -1) : 0,
    ];
    const score = ((votes.reduce((x, y) => x + y, 0) + votes.length) / (2 * votes.length)) * 10;
    const rets = close.slice(-21).slice(1).map((v, i) => v / close.slice(-21)[i] - 1);
    const vol = Math.sqrt(rets.reduce((x, y) => x + y * y, 0) / Math.max(1, rets.length));
    const window = (n: number) => ({ low: Math.min(...low.slice(-n)), high: Math.max(...high.slice(-n)) });

    return {
      data: cut(all), overlays, close: c, rsi: r, macd: { line: ml, signal: ms, hist: last(ind.macd.hist) },
      stoch: { k, d }, adx: a, score,
      trend: s50 != null && s200 != null ? (c > s50 && s50 > s200 ? "Uptrend" : c < s50 && s50 < s200 ? "Downtrend" : "Sideways") : "–",
      momentum: ml != null && ms != null ? (ml > ms ? "Positive" : "Negative") : "–",
      volatility: vol < 0.015 ? "Low" : vol < 0.03 ? "Moderate" : "High",
      levels: [20, 60, 120].map(window),
      mini: {
        rsi: ind.rsi.slice(-MINI_SESSIONS),
        macd: { line: ind.macd.line.slice(-MINI_SESSIONS), signal: ind.macd.signal.slice(-MINI_SESSIONS), hist: ind.macd.hist.slice(-MINI_SESSIONS) },
        stoch: { k: ind.stoch.k.slice(-MINI_SESSIONS), d: ind.stoch.d.slice(-MINI_SESSIONS) },
      },
    };
  }, [history.data, range, shown]);

  const flip = (k: OverlayKey) => setShown((s) => (s.includes(k) ? s.filter((x) => x !== k) : [...s, k]));
  const q = stock.data?.quote;

  return (
    <>
      <PageHeader icon={Activity} title="Technical Analysis" sub="Indicators and technical insights from daily prices (adjusted for corporate actions)"
        right={<button className="btn-outline" onClick={() => toggle(sym)}><Star size={16} fill={has(sym) ? "currentColor" : "none"} /> {has(sym) ? "In watchlist" : "Add to watchlist"}</button>} />

      <section className="card">
        <div className="ta-head">
          <span className="logo-badge">{sym.slice(0, 4)}</span>
          <div><b style={{ fontSize: 18 }}>{sym}</b><div className="small muted">{stock.data?.company_name}</div></div>
          <div><b style={{ fontSize: 20 }}>{price(q?.close)}</b><div className="small"><span className={(q?.change ?? 0) >= 0 ? "up" : "down"}>{signed(q?.change)}</span> (<Change value={q?.change_pct} />)</div></div>
          <div className="ta-tools">
            <SymbolPicker onSelect={(s) => navigate(`/technical/${s}`)} />
            <div className="seg-mini">
              {Object.keys(RANGE_SESSIONS).map((r) => <button key={r} className={r === range ? "on" : ""} onClick={() => setRange(r)}>{r}</button>)}
            </div>
          </div>
        </div>
        <div className="chips" style={{ margin: "10px 0" }}>
          {(Object.keys(OVERLAYS) as OverlayKey[]).map((k) => (
            <button key={k} className={shown.includes(k) ? "chip on" : "chip"} style={shown.includes(k) ? { borderColor: OVERLAYS[k].color, color: OVERLAYS[k].color } : undefined} onClick={() => flip(k)}>
              {OVERLAYS[k].label}
            </button>
          ))}
        </div>
        <Async query={history} height={460}>
          {() => (view ? <TechnicalChart data={view.data} overlays={view.overlays} volume height={460} /> : <div className="empty">Not enough history.</div>)}
        </Async>
      </section>

      {view && (
        <>
          <div className="pill-label mt"><Activity size={14} /> Indicators</div>
          <div className="grid row-3-equal">
            <MiniCard title="RSI (14)" value={view.rsi?.toFixed(1)} badge={rsiBadge(view.rsi)}>
              <MiniLines series={[{ values: view.mini.rsi, color: "#22c55e" }]} lines={[70, 50, 30]} domain={[0, 100]} />
            </MiniCard>
            <MiniCard title="MACD (12, 26, 9)" value={view.macd.line != null ? `${view.macd.line.toFixed(2)} / ${view.macd.signal?.toFixed(2)}` : "–"}
              badge={view.macd.line != null && view.macd.signal != null ? (view.macd.line > view.macd.signal ? ["Buy", "up"] : ["Sell", "down"]) : ["–", "info"]}>
              <MiniLines series={[{ values: view.mini.macd.line, color: "#38bdf8" }, { values: view.mini.macd.signal, color: "#f59e0b" }]} bars={view.mini.macd.hist} lines={[0]} />
            </MiniCard>
            <MiniCard title="Stochastic (14, 3, 3)" value={view.stoch.k != null ? `%K ${view.stoch.k.toFixed(1)} · %D ${view.stoch.d?.toFixed(1)}` : "–"} badge={stochBadge(view.stoch.k)}>
              <MiniLines series={[{ values: view.mini.stoch.k, color: "#38bdf8" }, { values: view.mini.stoch.d, color: "#f59e0b" }]} lines={[80, 50, 20]} domain={[0, 100]} />
            </MiniCard>
          </div>

          <div className="grid ta-bottom mt">
            <Card title="Pivot Points" right={<span className="small muted">next session, from last day's H/L/C</span>}>
              <Async query={setup} height={220}>
                {(s) => (
                  <table className="compact">
                    <thead><tr><th>Level</th><th className="num">Price</th></tr></thead>
                    <tbody>
                      {(["r3", "r2", "r1", "pivot", "s1", "s2", "s3"] as const).map((k) => (
                        <tr key={k} className={k === "pivot" ? "hl-row" : ""}>
                          <td className={k.startsWith("r") ? "down" : k.startsWith("s") ? "up" : ""}>{k === "pivot" ? "Pivot" : k.toUpperCase()}</td>
                          <td className="num">{price(s.pivots[k])}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                )}
              </Async>
            </Card>
            <div style={{ display: "grid", gap: 16, minWidth: 0 }}>
              <Card title="Key Levels" right={<span className="small muted">lowest low / highest high over 20, 60, 120 sessions</span>}>
                <table className="compact">
                  <tbody>
                    <tr><td>Support</td>{view.levels.map((l, i) => <td key={i} className="num up">{price(l.low)}</td>)}</tr>
                    <tr><td>Resistance</td>{view.levels.map((l, i) => <td key={i} className="num down">{price(l.high)}</td>)}</tr>
                  </tbody>
                </table>
              </Card>
              <div className="grid row-2-equal">
                <Card title="Technical Summary">
                  <div className="ta-summary">
                    <SummaryGauge score={view.score} />
                    <div className="small ta-facts">
                      <Fact label="Trend" value={view.trend} />
                      <Fact label="Momentum" value={view.momentum} />
                      <Fact label="Volatility" value={view.volatility} />
                    </div>
                  </div>
                </Card>
                <Card title="Technical Indicators">
                  <table className="compact">
                    <tbody>
                      <IndRow name="RSI (14)" value={view.rsi?.toFixed(1)} badge={rsiBadge(view.rsi)} />
                      <IndRow name="MACD" value={view.macd.line?.toFixed(2)} badge={view.macd.line != null && view.macd.signal != null ? (view.macd.line > view.macd.signal ? ["Buy", "up"] : ["Sell", "down"]) : ["–", "info"]} />
                      <IndRow name="Stochastic" value={view.stoch.k?.toFixed(1)} badge={stochBadge(view.stoch.k)} />
                      <IndRow name="ADX (14)" value={view.adx?.toFixed(1)} badge={view.adx == null ? ["–", "info"] : view.adx >= 25 ? ["Strong Trend", "up"] : view.adx < 20 ? ["Weak Trend", "warn"] : ["Developing", "info"]} />
                    </tbody>
                  </table>
                </Card>
              </div>
            </div>
          </div>
          <div className="note">Rules of thumb from daily data, not advice. The AI model already uses these indicators among its inputs; see AI Recommendation for its view.</div>
        </>
      )}
    </>
  );
}

function rsiBadge(r: number | null): [string, Tone] {
  if (r == null) return ["–", "info"];
  return r >= 70 ? ["Overbought", "down"] : r <= 30 ? ["Oversold", "up"] : ["Neutral", "info"];
}

function stochBadge(k: number | null): [string, Tone] {
  if (k == null) return ["–", "info"];
  return k >= 80 ? ["Overbought", "down"] : k <= 20 ? ["Oversold", "up"] : ["Neutral", "info"];
}

function MiniCard({ title, value, badge, children }: { title: string; value?: string; badge: [string, Tone]; children: ReactNode }) {
  return (
    <section className="card mini-ind">
      <div className="card-head"><h3>{title}</h3><span className="right"><b>{value ?? "–"}</b></span></div>
      {children}
      <span className={`tone-badge ${badge[1]}`}>{badge[0]}</span>
    </section>
  );
}

function MiniLines({ series, bars, lines = [], domain }: {
  series: Array<{ values: Series; color: string }>; bars?: Series; lines?: number[]; domain?: [number, number];
}) {
  const data = series[0].values.map((_, i) => ({
    i, ...Object.fromEntries(series.map((s, j) => [`s${j}`, s.values[i]])), bar: bars?.[i] ?? null,
  }));
  return (
    <ResponsiveContainer width="100%" height={130}>
      <ComposedChart data={data} margin={{ top: 6, right: 4, left: 0, bottom: 0 }}>
        <YAxis orientation="right" width={34} tick={{ fill: "var(--muted)", fontSize: 10 }} domain={domain ?? ["auto", "auto"]} ticks={domain ? lines : undefined} />
        {lines.map((l) => <ReferenceLine key={l} y={l} stroke="var(--muted)" strokeDasharray="3 3" />)}
        {bars && (
          <Bar dataKey="bar" isAnimationActive={false}>
            {data.map((d) => <Cell key={d.i} fill={(d.bar ?? 0) >= 0 ? "var(--up)" : "var(--down)"} />)}
          </Bar>
        )}
        {series.map((s, j) => <Line key={j} dataKey={`s${j}`} stroke={s.color} dot={false} strokeWidth={1.6} isAnimationActive={false} connectNulls />)}
      </ComposedChart>
    </ResponsiveContainer>
  );
}

function SummaryGauge({ score }: { score: number }) {
  const label = score >= 6.5 ? "Buy" : score <= 3.5 ? "Sell" : "Neutral";
  const color = score >= 6.5 ? "var(--up)" : score <= 3.5 ? "var(--down)" : "var(--warn)";
  const r = 34, c = 2 * Math.PI * r;
  return (
    <svg width="90" height="90" viewBox="0 0 90 90" aria-label={`Technical score ${score.toFixed(1)} of 10`}>
      <circle cx="45" cy="45" r={r} fill="none" stroke="var(--border)" strokeWidth="6" />
      <circle cx="45" cy="45" r={r} fill="none" stroke={color} strokeWidth="6" strokeLinecap="round"
        strokeDasharray={`${(c * score) / 10} ${c}`} transform="rotate(-90 45 45)" />
      <text x="45" y="44" textAnchor="middle" fontSize="15" fontWeight="700" fill={color}>{label}</text>
      <text x="45" y="61" textAnchor="middle" fontSize="11" fill="var(--muted)">{score.toFixed(1)}/10</text>
    </svg>
  );
}

function Fact({ label, value }: { label: string; value: string }) {
  const good = ["Uptrend", "Positive", "Low"].includes(value), bad = ["Downtrend", "Negative", "High"].includes(value);
  const Icon = good ? ArrowUpRight : bad ? ArrowDownRight : Minus;
  return <div><span className="muted">{label}</span><span className={good ? "up" : bad ? "down" : "warn-text"}><Icon size={13} /> {value}</span></div>;
}

function IndRow({ name, value, badge }: { name: string; value?: string; badge: [string, Tone] }) {
  return <tr><td>{name}</td><td className="num">{value ?? "–"}</td><td><span className={`tone-badge ${badge[1]}`}>{badge[0]}</span></td></tr>;
}
