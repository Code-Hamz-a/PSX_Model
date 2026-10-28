import { ChevronLeft, ChevronRight, Star, Trash2 } from "lucide-react";
import { useMemo, useState } from "react";
import { Link } from "react-router-dom";
import { useHistories, useScreener } from "../api/hooks";
import type { ScreenerRow } from "../api/types";
import { Sparkline } from "../components/charts";
import { SymbolPicker } from "../components/SymbolPicker";
import { Async } from "../components/ui";
import { compact, labelClass, price, trendClass } from "../lib/format";
import { useWatchlist } from "../lib/storage";
import { useFavourites } from "../lib/stores";

const GROUPS: Record<string, RegExp> = {
  Banking: /bank|modaraba|leasing/i,
  Technology: /technology|communication/i,
  Energy: /oil|gas|power|refinery|energy/i,
};
const PAGE = 12;

const groupOf = (sector: string) => Object.keys(GROUPS).find((g) => GROUPS[g].test(sector)) ?? sector;

export function Watchlist() {
  const screener = useScreener();
  const { symbols, toggle } = useWatchlist();
  const { favs, isFav, toggleFav } = useFavourites();
  const [tab, setTab] = useState("All Stocks");
  const [page, setPage] = useState(1);

  const rows = useMemo(() => {
    const bySymbol = new Map((screener.data?.items ?? []).map((r) => [r.symbol, r]));
    return symbols.map((s) => bySymbol.get(s)).filter((r): r is ScreenerRow => !!r);
  }, [screener.data, symbols]);
  const others = [...new Set(rows.map((r) => groupOf(r.sector)))].filter((g) => !(g in GROUPS)).sort();

  const filtered = rows.filter((r) =>
    tab === "All Stocks" ? true : tab === "Favourites" ? isFav(r.symbol) : groupOf(r.sector) === tab);
  const pages = Math.max(1, Math.ceil(filtered.length / PAGE));
  const current = Math.min(page, pages);
  const shown = filtered.slice((current - 1) * PAGE, current * PAGE);
  const select = (t: string) => { setTab(t); setPage(1); };

  return (
    <>
      <div className="page-head">
        <div className="title-with-icon">
          <Star size={30} fill="currentColor" />
          <div>
            <h1 className="page-title">My Watchlist</h1>
            <div className="page-sub">Track your favourite stocks with daily prices and AI insights.</div>
          </div>
        </div>
        <div className="add-stock"><SymbolPicker placeholder="+ Add Stock" onSelect={(s) => { if (!symbols.includes(s)) toggle(s); }} /></div>
      </div>

      <div className="filter-tabs">
        {["All Stocks", "Favourites", ...Object.keys(GROUPS)].map((t) => (
          <button key={t} className={t === tab ? "on" : ""} onClick={() => select(t)}>
            {t === "Favourites" ? `Favourites (${favs.filter((f) => symbols.includes(f)).length})` : t}
          </button>
        ))}
        {others.length > 0 && (
          <select className={others.includes(tab) ? "on" : ""} value={others.includes(tab) ? tab : ""} onChange={(e) => e.target.value && select(e.target.value)}>
            <option value="">More…</option>
            {others.map((o) => <option key={o} value={o}>{o}</option>)}
          </select>
        )}
      </div>

      <section className="card">
        <Async query={screener} height={400}>
          {() => shown.length === 0 ? (
            <div className="empty">
              {symbols.length === 0 ? "Your watchlist is empty. Add a stock with the box above." : "No stocks in this group."}
            </div>
          ) : (
            <WatchTable rows={shown} offset={(current - 1) * PAGE} isFav={isFav} toggleFav={toggleFav} remove={toggle} />
          )}
        </Async>
        <div className="pager">
          <span className="small muted">
            Showing {filtered.length ? (current - 1) * PAGE + 1 : 0}-{Math.min(current * PAGE, filtered.length)} of {filtered.length} stocks
            {screener.data && ` · prices as of ${screener.data.as_of}`}
          </span>
          <div style={{ display: "flex", gap: 4 }}>
            <button disabled={current === 1} onClick={() => setPage(current - 1)}><ChevronLeft size={16} /></button>
            <button className="on">{current}</button>
            <button disabled={current === pages} onClick={() => setPage(current + 1)}><ChevronRight size={16} /></button>
          </div>
        </div>
      </section>
    </>
  );
}

function WatchTable({ rows, offset, isFav, toggleFav, remove }: {
  rows: ScreenerRow[]; offset: number; isFav: (s: string) => boolean; toggleFav: (s: string) => void; remove: (s: string) => void;
}) {
  const histories = useHistories(rows.map((r) => r.symbol), "1M");
  return (
    <div style={{ overflowX: "auto" }}>
      <table className="watch-table">
        <thead>
          <tr>
            <th>#</th><th>Symbol</th><th className="num">Last Price</th><th className="num">Change</th>
            <th>Trend (1M)</th><th className="num">Volume</th><th>AI (1W)</th><th />
          </tr>
        </thead>
        <tbody>
          {rows.map((r, i) => {
            const change = r.change_pct != null ? r.close - r.close / (1 + r.change_pct) : null;
            const closes = (histories[i]?.data ?? []).map((c) => c.close);
            return (
              <tr key={r.symbol}>
                <td className="muted">{offset + i + 1}</td>
                <td>
                  <Link to={`/stocks/${r.symbol}`} className="sym-cell">
                    <span className="logo-mini">{r.symbol.slice(0, 4)}</span>
                    <span><b>{r.symbol}</b><div className="small muted">{r.company_name}</div></span>
                  </Link>
                </td>
                <td className="num">{price(r.close)}<div className="small muted">PKR</div></td>
                <td className={`num ${trendClass(r.change_pct)}`}>
                  {change != null ? `${change >= 0 ? "+" : ""}${change.toFixed(2)}` : "–"}
                  <div className="small">({r.change_pct != null ? `${(r.change_pct * 100).toFixed(2)}%` : "–"})</div>
                </td>
                <td><Sparkline data={closes} width={100} height={30} /></td>
                <td className="num">{compact(r.volume)}</td>
                <td>{r.signal_5 ? <span className={`label-pill small-pill ${labelClass(r.signal_5)}`}>{r.signal_5}</span> : <span className="muted small">not rated</span>}</td>
                <td className="row-actions">
                  <button title={isFav(r.symbol) ? "Remove from favourites" : "Add to favourites"} onClick={() => toggleFav(r.symbol)}>
                    <Star size={17} fill={isFav(r.symbol) ? "currentColor" : "none"} className={isFav(r.symbol) ? "star-on" : ""} />
                  </button>
                  <button title="Remove from watchlist" onClick={() => remove(r.symbol)}><Trash2 size={16} /></button>
                </td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}
