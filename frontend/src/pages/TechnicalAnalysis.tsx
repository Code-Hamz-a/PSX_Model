import { useMemo, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import { useStock, useStockHistory } from "../api/hooks";
import type { Range } from "../api/types";
import { TechnicalChart, type Overlay } from "../components/charts";
import { Async, Card, Segmented } from "../components/ui";
import { SymbolPicker } from "../components/SymbolPicker";
import { bollinger, macd, rsi, sma } from "../lib/indicators";
import { price } from "../lib/format";

const RANGE_SESSIONS: Record<string, number> = { "3M": 63, "6M": 126, "1Y": 252, "2Y": 504 };
const OVERLAYS = {
  sma20: { label: "SMA 20", color: "#38bdf8" },
  sma50: { label: "SMA 50", color: "#f59e0b" },
  sma200: { label: "SMA 200", color: "#a855f7" },
  bb: { label: "Bollinger (20, 2)", color: "#94a3b8" },
} as const;
type OverlayKey = keyof typeof OVERLAYS;

/** Plain-language reading of the latest indicator values. */
function readings(close: number, s50: number | null, s200: number | null, r: number | null, hist: number | null) {
  const out: string[] = [];
  if (s50 != null && s200 != null) {
    out.push(s50 > s200 ? "50-day average is above the 200-day average (long-term uptrend)." : "50-day average is below the 200-day average (long-term downtrend).");
  }
  if (s200 != null) out.push(`Price is ${close > s200 ? "above" : "below"} its 200-day average.`);
  if (r != null) out.push(`RSI ${r.toFixed(0)}: ${r >= 70 ? "overbought, rallies often pause here" : r <= 30 ? "oversold, selling may be stretched" : "neutral"}.`);
  if (hist != null) out.push(`MACD histogram is ${hist >= 0 ? "positive (momentum improving)" : "negative (momentum weakening)"}.`);
  return out;
}

export function TechnicalAnalysis() {
  const { symbol = "OGDC" } = useParams();
  const sym = symbol.toUpperCase();
  const navigate = useNavigate();
  const [range, setRange] = useState("1Y");
  const [shown, setShown] = useState<OverlayKey[]>(["sma50", "sma200"]);
  // Load 5 years so the 200-day average is warmed up for any visible range.
  const history = useStockHistory(sym, "5Y" as Range);
  const stock = useStock(sym);

  const view = useMemo(() => {
    const all = history.data ?? [];
    if (!all.length) return null;
    const closes = all.map((d) => d.close);
    const bb = bollinger(closes);
    const series = {
      sma20: sma(closes, 20), sma50: sma(closes, 50), sma200: sma(closes, 200),
      bbUpper: bb.upper, bbLower: bb.lower, rsi: rsi(closes), macd: macd(closes),
    };
    const from = Math.max(0, all.length - RANGE_SESSIONS[range]);
    const cut = <T,>(a: T[]) => a.slice(from);
    const overlays: Overlay[] = [];
    for (const k of shown) {
      if (k === "bb") {
        overlays.push({ name: "BB upper", values: cut(series.bbUpper), color: OVERLAYS.bb.color, dashed: true });
        overlays.push({ name: "BB lower", values: cut(series.bbLower), color: OVERLAYS.bb.color, dashed: true });
      } else {
        overlays.push({ name: OVERLAYS[k].label, values: cut(series[k]), color: OVERLAYS[k].color });
      }
    }
    const last = all.length - 1;
    return {
      data: cut(all),
      overlays,
      rsi: cut(series.rsi),
      macd: { line: cut(series.macd.line), signal: cut(series.macd.signal), hist: cut(series.macd.hist) },
      notes: readings(closes[last], series.sma50[last], series.sma200[last], series.rsi[last], series.macd.hist[last]),
    };
  }, [history.data, range, shown]);

  const toggle = (k: OverlayKey) => setShown((s) => (s.includes(k) ? s.filter((x) => x !== k) : [...s, k]));

  return (
    <>
      <h1 className="page-title">Technical Analysis</h1>
      <div className="page-sub">Price with moving averages and Bollinger bands, RSI and MACD. Prices adjusted for corporate actions.</div>
      <Card
        title={<>{sym} <span className="small muted">{stock.data?.company_name} · {price(stock.data?.quote.close)}</span></>}
        right={
          <>
            <SymbolPicker onSelect={(s) => navigate(`/technical/${s}`)} />
            <Segmented options={Object.keys(RANGE_SESSIONS)} value={range} onChange={setRange} />
          </>
        }
      >
        <div style={{ display: "flex", gap: 14, flexWrap: "wrap", marginBottom: 10 }} className="small">
          {(Object.keys(OVERLAYS) as OverlayKey[]).map((k) => (
            <label key={k} style={{ color: OVERLAYS[k].color }}>
              <input type="checkbox" checked={shown.includes(k)} onChange={() => toggle(k)} /> {OVERLAYS[k].label}
            </label>
          ))}
          <span className="muted" style={{ marginLeft: "auto" }}>Panes: price · RSI (14) · MACD (12, 26, 9)</span>
        </div>
        <Async query={history} height={640}>
          {() => (view ? <TechnicalChart data={view.data} overlays={view.overlays} rsi={view.rsi} macd={view.macd} /> : null)}
        </Async>
      </Card>
      {view && (
        <Card className="mt" title="Reading the indicators">
          <ul style={{ margin: 0, paddingLeft: 18 }}>
            {view.notes.map((n) => <li key={n}>{n}</li>)}
          </ul>
          <div className="note">Rules of thumb only. The AI model already uses these indicators among its inputs.</div>
        </Card>
      )}
    </>
  );
}
