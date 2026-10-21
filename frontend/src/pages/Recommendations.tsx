import { ChevronLeft, ChevronRight, RefreshCw, Sparkles, Star } from "lucide-react";
import { useMemo, useState } from "react";
import { useNavigate } from "react-router-dom";
import { usePredictions } from "../api/hooks";
import type { Prediction } from "../api/types";
import { Async, Card, Change, Segmented } from "../components/ui";
import { date, pct, price } from "../lib/format";
import { useWatchlist } from "../lib/storage";

type SortKey = "score" | "upside" | "change" | "symbol";
const SORTS: Record<SortKey, string> = { score: "AI score", upside: "Upside", change: "Today's change", symbol: "Symbol" };
const LABELS = ["All", "Strong Buy", "Buy", "Hold", "Sell", "Strong Sell"];
const PAGE_SIZES = [10, 25, 50];
const HORIZON_SHORT: Record<number, string> = { 1: "Next day", 5: "1W", 20: "1M", 63: "3M", 126: "6M", 252: "1Y" };

const labelClass = (l: string | null) => (l ?? "hold").toLowerCase().replace(" ", "-");

function ScoreRing({ score }: { score: number | null }) {
  const s = score ?? 0;
  const r = 15, c = 2 * Math.PI * r;
  const color = s >= 80 ? "var(--up)" : s <= 20 ? "var(--down)" : "var(--warn)";
  return (
    <svg width="40" height="40" viewBox="0 0 40 40" aria-label={`AI score ${Math.round(s)}`}>
      <circle cx="20" cy="20" r={r} fill="none" stroke="var(--border)" strokeWidth="3" />
      <circle cx="20" cy="20" r={r} fill="none" stroke={color} strokeWidth="3" strokeLinecap="round"
        strokeDasharray={`${(c * s) / 100} ${c}`} transform="rotate(-90 20 20)" />
      <text x="20" y="24" textAnchor="middle" fontSize="11" fontWeight="700" fill="var(--text)">{Math.round(s)}</text>
    </svg>
  );
}

function Target({ target, ret }: { target: number | null; ret: number | null }) {
  if (target == null) return <span className="muted">–</span>;
  return <>{price(target)}<div className="small"><Change value={ret} /></div></>;
}

function sortRows(rows: Prediction[], key: SortKey, horizon: number) {
  const upside = (r: Prediction) => (horizon === 5 ? r.exp_return_5 : r.exp_return_20) ?? -1;
  const by: Record<SortKey, (a: Prediction, b: Prediction) => number> = {
    score: (a, b) => (b.score ?? 0) - (a.score ?? 0),
    upside: (a, b) => upside(b) - upside(a) || (b.score ?? 0) - (a.score ?? 0),
    change: (a, b) => (b.change_pct ?? -1) - (a.change_pct ?? -1),
    symbol: (a, b) => a.symbol.localeCompare(b.symbol),
  };
  return [...rows].sort(by[key]);
}

export function Recommendations() {
  const [horizon, setHorizon] = useState(() => Number(new URLSearchParams(window.location.search).get("h")) || 5);
  const [sector, setSector] = useState("");
  const [label, setLabel] = useState("All");
  const [sort, setSort] = useState<SortKey>("score");
  const [page, setPage] = useState(1);
  const [pageSize, setPageSize] = useState(10);
  const preds = usePredictions(horizon);
  const { has, toggle } = useWatchlist();
  const navigate = useNavigate();

  const items = preds.data?.items ?? [];
  const sectors = useMemo(() => [...new Set(items.map((i) => i.sector ?? ""))].filter(Boolean).sort(), [items]);
  const rows = useMemo(
    () => sortRows(items.filter((i) => (!sector || i.sector === sector) && (label === "All" || i.label === label)), sort, horizon),
    [items, sector, label, sort, horizon],
  );
  const pages = Math.max(1, Math.ceil(rows.length / pageSize));
  const current = Math.min(page, pages);
  const shown = rows.slice((current - 1) * pageSize, current * pageSize);
  const reset = () => setPage(1);

  return (
    <>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-end", gap: 12, flexWrap: "wrap", marginBottom: 14 }}>
        <div>
          <h1 className="page-title" style={{ display: "flex", alignItems: "center", gap: 8 }}><Sparkles size={22} /> AI Recommendation</h1>
          <div className="page-sub" style={{ marginBottom: 0 }}>
            AI-powered stock recommendations from machine learning (LightGBM) and deep learning (LSTM) models
            on technical and market data.
          </div>
        </div>
        <div style={{ display: "flex", gap: 8, flexWrap: "wrap", alignItems: "center" }}>
          <Segmented options={[1, 5, 20, 63, 126, 252]} value={horizon} onChange={(h) => { setHorizon(h); reset(); }} format={(h) => HORIZON_SHORT[h] ?? `${h}D`} />
          <select value={sector} onChange={(e) => { setSector(e.target.value); reset(); }}>
            <option value="">All sectors</option>
            {sectors.map((s) => <option key={s}>{s}</option>)}
          </select>
          <select value={label} onChange={(e) => { setLabel(e.target.value); reset(); }}>
            {LABELS.map((l) => <option key={l} value={l}>{l === "All" ? "All signals" : l}</option>)}
          </select>
          <select value={sort} onChange={(e) => setSort(e.target.value as SortKey)}>
            {(Object.keys(SORTS) as SortKey[]).map((k) => <option key={k} value={k}>Sort by: {SORTS[k]}</option>)}
          </select>
        </div>
      </div>

      <Card>
        <Async query={preds} height={480}>
          {(p) => (
            <>
              <div style={{ overflowX: "auto" }}>
                <table>
                  <thead>
                    <tr>
                      <th /><th>Symbol</th><th>Company</th><th className="num">Price</th><th className="num">AI Score</th>
                      <th>Recommendation</th><th>Confidence</th><th className="num">Target (5D)</th>
                      <th className="num">Target (20D)</th><th className="num">Hit rate ({horizon}D)</th>
                    </tr>
                  </thead>
                  <tbody>
                    {shown.map((r) => (
                      <tr key={r.symbol} className="clickable" onClick={() => navigate(`/stocks/${r.symbol}`)}>
                        <td onClick={(e) => { e.stopPropagation(); toggle(r.symbol); }} title="Watchlist">
                          <Star size={15} fill={has(r.symbol) ? "#fbbf24" : "none"} color={has(r.symbol) ? "#fbbf24" : "var(--muted)"} />
                        </td>
                        <td><div className="logo-mini">{r.symbol.slice(0, 4)}</div></td>
                        <td><b>{r.symbol}</b><div className="small muted">{r.company_name}</div></td>
                        <td className="num">{price(r.close)}<div className="small"><Change value={r.change_pct} /></div></td>
                        <td className="num"><ScoreRing score={r.score} /></td>
                        <td><span className={`label-pill ${labelClass(r.label)}`}>{r.label ?? r.signal}</span></td>
                        <td>
                          <span className="small">{(r.prob * 100).toFixed(1)}%</span>
                          <div className="conf-bar"><div style={{ width: `${Math.min(100, Math.max(0, (r.prob - 0.3) / 0.45) * 100)}%` }} /></div>
                        </td>
                        <td className="num"><Target target={r.target_5} ret={r.exp_return_5} /></td>
                        <td className="num"><Target target={r.target_20} ret={r.exp_return_20} /></td>
                        <td className="num">{pct(horizon === 5 ? r.exp_hit_5 : r.exp_hit_20, 0, false)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>

              <div className="pager">
                <span className="small muted">
                  Showing {rows.length ? (current - 1) * pageSize + 1 : 0} to {Math.min(current * pageSize, rows.length)} of {rows.length} recommendations
                </span>
                <div style={{ display: "flex", gap: 6, alignItems: "center" }}>
                  <button disabled={current === 1} onClick={() => setPage(current - 1)}><ChevronLeft size={14} /></button>
                  {Array.from({ length: pages }, (_, i) => i + 1)
                    .filter((n) => n === 1 || n === pages || Math.abs(n - current) <= 1)
                    .map((n, i, arr) => (
                      <span key={n} style={{ display: "contents" }}>
                        {i > 0 && n - arr[i - 1] > 1 && <span className="muted">…</span>}
                        <button className={n === current ? "on" : ""} onClick={() => setPage(n)}>{n}</button>
                      </span>
                    ))}
                  <button disabled={current === pages} onClick={() => setPage(current + 1)}><ChevronRight size={14} /></button>
                  <select value={pageSize} onChange={(e) => { setPageSize(Number(e.target.value)); reset(); }}>
                    {PAGE_SIZES.map((n) => <option key={n} value={n}>{n} / page</option>)}
                  </select>
                </div>
              </div>

              <div className="pager" style={{ borderTop: "1px solid var(--border)", paddingTop: 10 }}>
                <span className="small muted">
                  AI recommendations are for informational purposes only. Please do your own research before investing.
                </span>
                <span className="small muted" style={{ display: "flex", alignItems: "center", gap: 8 }}>
                  Last updated: {date(p.as_of)} close
                  <button className="icon-btn" style={{ width: 28, height: 28 }} title="Refresh" onClick={() => preds.refetch()}>
                    <RefreshCw size={13} />
                  </button>
                </span>
              </div>
            </>
          )}
        </Async>
      </Card>
      <div className="note">
        <b>AI Score</b>: percentile of the ensemble's outperformance probability among today's 150 most liquid stocks
        (top 20% = Buy, top 10% = Strong Buy; bottom 20% = Sell). <b>Targets</b> are not price forecasts: they apply the
        average return that stocks in the same score band actually earned out-of-sample (2018 onward) to today's price.
        <b> Hit rate</b> is how often those stocks rose over the period. {preds.data?.source}
      </div>
    </>
  );
}
