import { useMemo, useState, type ReactNode } from "react";
import { Cell, Pie, PieChart, ResponsiveContainer } from "recharts";
import { useStockHistory } from "../api/hooks";
import type { Range } from "../api/types";
import { bollinger, ema, macd, rsi, sma } from "../lib/indicators";
import { price } from "../lib/format";
import { TechnicalChart, type Overlay } from "./charts";
import { Async, RANGES, Segmented } from "./ui";

/** Low ── marker ── High bar (day range, 52-week range). */
export function RangeBar({ label, low, high, value }: {
  label: string; low: number | null; high: number | null; value: number | null;
}) {
  const pos = low != null && high != null && value != null && high > low
    ? Math.min(100, Math.max(0, ((value - low) / (high - low)) * 100)) : null;
  return (
    <div className="range-bar">
      <div className="small muted">{label}</div>
      <div className="range-bar__row">
        <span className="small">{price(low)}</span>
        <div className="range-bar__track">
          {pos != null && <div className="range-bar__fill" style={{ width: `${pos}%` }} />}
          {pos != null && <div className="range-bar__dot" style={{ left: `${pos}%` }} />}
        </div>
        <span className="small">{price(high)}</span>
      </div>
    </div>
  );
}

/** Donut with a centre label, e.g. advancers / decliners / unchanged. */
export function Donut({ parts, center, sub }: {
  parts: Array<{ label: string; value: number; color: string }>; center: ReactNode; sub?: string;
}) {
  return (
    <div style={{ position: "relative", width: 150, height: 150 }}>
      <ResponsiveContainer width="100%" height="100%">
        <PieChart>
          <Pie data={parts} dataKey="value" innerRadius={48} outerRadius={70} paddingAngle={2} stroke="none" isAnimationActive={false}>
            {parts.map((p) => <Cell key={p.label} fill={p.color} />)}
          </Pie>
        </PieChart>
      </ResponsiveContainer>
      <div className="donut-center">
        <div className="small muted">{sub}</div>
        <div style={{ fontWeight: 700, fontSize: 20 }}>{center}</div>
      </div>
    </div>
  );
}

/** Chip toggle group like "MA  MACD  RSI  EMA  BOLL  Volume". */
export function Chips<T extends string>({ options, on, toggle, labels }: {
  options: readonly T[]; on: T[]; toggle: (v: T) => void; labels?: Record<T, string>;
}) {
  return (
    <div className="chips">
      {options.map((o) => (
        <button key={o} className={on.includes(o) ? "chip on" : "chip"} onClick={() => toggle(o)}>
          {labels?.[o] ?? o}
        </button>
      ))}
    </div>
  );
}

const SESSIONS: Record<Range, number> = { "1M": 21, "3M": 63, "6M": 126, "1Y": 252, "5Y": 1260, ALL: 100000 };
export const INDICATORS = ["MA", "EMA", "BOLL", "Volume", "RSI", "MACD"] as const;
export type Indicator = (typeof INDICATORS)[number];

/** Candlestick chart with indicator chips; indicators are computed on 5 years of history
 * so long averages are warmed up for any visible range. */
export function StockChart({ symbol, height = 520, initial = ["MA", "Volume", "RSI", "MACD"] }: {
  symbol: string; height?: number; initial?: Indicator[];
}) {
  const [range, setRange] = useState<Range>("1Y");
  const [on, setOn] = useState<Indicator[]>(initial);
  const history = useStockHistory(symbol, range === "ALL" ? "ALL" : "5Y");
  const toggle = (k: Indicator) => setOn((s) => (s.includes(k) ? s.filter((x) => x !== k) : [...s, k]));

  const view = useMemo(() => {
    const all = history.data ?? [];
    if (!all.length) return null;
    const closes = all.map((d) => d.close);
    const from = Math.max(0, all.length - SESSIONS[range]);
    const cut = <T,>(a: T[]) => a.slice(from);
    const overlays: Overlay[] = [];
    if (on.includes("MA")) {
      overlays.push({ name: "SMA 50", values: cut(sma(closes, 50)), color: "#f59e0b" });
      overlays.push({ name: "SMA 200", values: cut(sma(closes, 200)), color: "#a855f7" });
    }
    if (on.includes("EMA")) overlays.push({ name: "EMA 20", values: cut(ema(closes, 20)), color: "#38bdf8" });
    if (on.includes("BOLL")) {
      const bb = bollinger(closes);
      overlays.push({ name: "BB upper", values: cut(bb.upper), color: "#94a3b8", dashed: true });
      overlays.push({ name: "BB lower", values: cut(bb.lower), color: "#94a3b8", dashed: true });
    }
    const m = macd(closes);
    return {
      data: cut(all),
      overlays,
      rsi: on.includes("RSI") ? cut(rsi(closes)) : undefined,
      macd: on.includes("MACD") ? { line: cut(m.line), signal: cut(m.signal), hist: cut(m.hist) } : undefined,
      last: all[all.length - 1],
    };
  }, [history.data, range, on]);

  return (
    <div>
      <div className="chart-toolbar">
        <Segmented options={RANGES} value={range} onChange={setRange} />
        {view && (
          <span className="small muted">
            O {price(view.last.open)} · H {price(view.last.high)} · L {price(view.last.low)} · C {price(view.last.close)}
          </span>
        )}
      </div>
      <Async query={history} height={height}>
        {() => view && (
          <TechnicalChart data={view.data} overlays={view.overlays} rsi={view.rsi} macd={view.macd}
            volume={on.includes("Volume")} height={height} />
        )}
      </Async>
      <div className="chart-footer">
        <Chips options={INDICATORS} on={on} toggle={toggle}
          labels={{ MA: "MA 50/200", EMA: "EMA 20", BOLL: "BOLL", Volume: "Volume", RSI: "RSI", MACD: "MACD" }} />
        <span className="small muted">Prices adjusted for dividends, bonus and splits</span>
      </div>
    </div>
  );
}
