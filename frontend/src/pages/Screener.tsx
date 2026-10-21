import { type ReactNode, useMemo, useState } from "react";
import { useNavigate } from "react-router-dom";
import { useScreener } from "../api/hooks";
import type { ScreenerRow, SignalLabel } from "../api/types";
import { Async, Card, Change, SignalBadge } from "../components/ui";
import { compact, date, pct, price, trendClass } from "../lib/format";

type SortKey = keyof ScreenerRow;

interface Filters {
  q: string;
  sector: string;
  signal: "" | SignalLabel;
  minValue: number;
  rsi: "" | "oversold" | "overbought";
  trend: "" | "above200" | "below200";
  near52wHigh: boolean;
}

const INITIAL: Filters = { q: "", sector: "", signal: "", minValue: 1e6, rsi: "", trend: "", near52wHigh: false };

const MIN_VALUE_OPTIONS: Array<[number, string]> = [
  [0, "Any liquidity"], [1e6, "≥ 1M PKR/day"], [1e7, "≥ 10M PKR/day"], [1e8, "≥ 100M PKR/day"],
];

const COLUMNS: Array<{ key: SortKey; label: string; render: (r: ScreenerRow) => ReactNode }> = [
  { key: "close", label: "Close", render: (r) => price(r.close) },
  { key: "change_pct", label: "1D", render: (r) => <Change value={r.change_pct} /> },
  { key: "ret_1w", label: "1W", render: (r) => <Change value={r.ret_1w} digits={1} /> },
  { key: "ret_1m", label: "1M", render: (r) => <Change value={r.ret_1m} digits={1} /> },
  { key: "ret_ytd", label: "YTD", render: (r) => <Change value={r.ret_ytd} digits={1} /> },
  { key: "traded_value_20", label: "Avg value/day", render: (r) => compact(r.traded_value_20) },
  { key: "rsi_14", label: "RSI", render: (r) => r.rsi_14?.toFixed(0) ?? "–" },
  { key: "dist_sma_200", label: "vs 200d", render: (r) => <span className={trendClass(r.dist_sma_200)}>{pct(r.dist_sma_200, 1)}</span> },
  { key: "pos_52w", label: "52w pos.", render: (r) => (r.pos_52w == null ? "–" : `${(r.pos_52w * 100).toFixed(0)}%`) },
  { key: "prob_5", label: "AI 5d", render: (r) => (r.signal_5 ? <SignalBadge signal={r.signal_5} /> : <span className="muted">–</span>) },
];

function applyFilters(rows: ScreenerRow[], f: Filters) {
  const q = f.q.trim().toUpperCase();
  return rows.filter((r) =>
    (!q || r.symbol.includes(q) || (r.company_name ?? "").toUpperCase().includes(q))
    && (!f.sector || r.sector === f.sector)
    && (!f.signal || r.signal_5 === f.signal)
    && (r.traded_value_20 ?? 0) >= f.minValue
    && (f.rsi !== "oversold" || (r.rsi_14 ?? 50) <= 30)
    && (f.rsi !== "overbought" || (r.rsi_14 ?? 50) >= 70)
    && (f.trend !== "above200" || (r.dist_sma_200 ?? -1) > 0)
    && (f.trend !== "below200" || (r.dist_sma_200 ?? 1) < 0)
    && (!f.near52wHigh || (r.pos_52w ?? 0) >= 0.9),
  );
}

export function Screener() {
  const screener = useScreener();
  const [f, setF] = useState<Filters>(INITIAL);
  const [sort, setSort] = useState<{ key: SortKey; desc: boolean }>({ key: "traded_value_20", desc: true });
  const [limit, setLimit] = useState(100);
  const navigate = useNavigate();
  const set = <K extends keyof Filters>(k: K, v: Filters[K]) => setF((x) => ({ ...x, [k]: v }));

  const rows = screener.data?.items ?? [];
  const sectors = useMemo(() => [...new Set(rows.map((r) => r.sector))].sort(), [rows]);
  const filtered = useMemo(() => {
    const out = applyFilters(rows, f);
    const dir = sort.desc ? -1 : 1;
    return out.sort((a, b) => {
      const av = a[sort.key], bv = b[sort.key];
      if (av == null) return 1;
      if (bv == null) return -1;
      return (av < bv ? -1 : av > bv ? 1 : 0) * dir;
    });
  }, [rows, f, sort]);

  const header = (key: SortKey, label: string, num = true) => (
    <th className={`${num ? "num " : ""}clickable`} onClick={() => setSort((s) => ({ key, desc: s.key === key ? !s.desc : true }))}>
      {label}{sort.key === key ? (sort.desc ? " ▼" : " ▲") : ""}
    </th>
  );

  return (
    <>
      <h1 className="page-title">Stock Screener</h1>
      <div className="page-sub">Filter every active PSX stock by returns, liquidity, technicals and AI signal.</div>
      <Card>
        <div style={{ display: "flex", flexWrap: "wrap", gap: 10, alignItems: "center" }}>
          <input className="input" placeholder="Symbol or company…" value={f.q} onChange={(e) => set("q", e.target.value)} />
          <select value={f.sector} onChange={(e) => set("sector", e.target.value)}>
            <option value="">All sectors</option>
            {sectors.map((s) => <option key={s}>{s}</option>)}
          </select>
          <select value={f.minValue} onChange={(e) => set("minValue", Number(e.target.value))}>
            {MIN_VALUE_OPTIONS.map(([v, l]) => <option key={v} value={v}>{l}</option>)}
          </select>
          <select value={f.signal} onChange={(e) => set("signal", e.target.value as Filters["signal"])}>
            <option value="">Any AI signal</option>
            <option value="BUY">AI: BUY</option>
            <option value="HOLD">AI: HOLD</option>
            <option value="SELL">AI: SELL</option>
          </select>
          <select value={f.rsi} onChange={(e) => set("rsi", e.target.value as Filters["rsi"])}>
            <option value="">Any RSI</option>
            <option value="oversold">Oversold (RSI ≤ 30)</option>
            <option value="overbought">Overbought (RSI ≥ 70)</option>
          </select>
          <select value={f.trend} onChange={(e) => set("trend", e.target.value as Filters["trend"])}>
            <option value="">Any trend</option>
            <option value="above200">Above 200-day average</option>
            <option value="below200">Below 200-day average</option>
          </select>
          <label className="small">
            <input type="checkbox" checked={f.near52wHigh} onChange={(e) => set("near52wHigh", e.target.checked)} /> Near 52-week high
          </label>
          <button className="input" onClick={() => setF(INITIAL)}>Reset</button>
        </div>
      </Card>

      <Card className="mt" title={`${filtered.length} stocks`} right={screener.data && <span className="small muted">as of {date(screener.data.as_of)}</span>}>
        <Async query={screener} height={400}>
          {() => (
            <div style={{ overflowX: "auto" }}>
              <table>
                <thead>
                  <tr>
                    {header("symbol", "Symbol", false)}
                    {header("sector", "Sector", false)}
                    {COLUMNS.map((c) => header(c.key, c.label))}
                  </tr>
                </thead>
                <tbody>
                  {filtered.slice(0, limit).map((r) => (
                    <tr key={r.symbol} className="clickable" onClick={() => navigate(`/stocks/${r.symbol}`)}>
                      <td><b>{r.symbol}</b><div className="small muted">{r.company_name}</div></td>
                      <td className="small muted">{r.sector}</td>
                      {COLUMNS.map((c) => <td key={c.key} className="num">{c.render(r)}</td>)}
                    </tr>
                  ))}
                </tbody>
              </table>
              {filtered.length > limit && (
                <div style={{ textAlign: "center", marginTop: 12 }}>
                  <button className="input" onClick={() => setLimit((l) => l + 100)}>Show more</button>
                </div>
              )}
            </div>
          )}
        </Async>
      </Card>
    </>
  );
}
