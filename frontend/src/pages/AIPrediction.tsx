import { BrainCircuit, ChartLine } from "lucide-react";
import { useMemo, useState } from "react";
import { Link } from "react-router-dom";
import { useIndexChart, useIndices, usePredictions } from "../api/hooks";
import type { IndexHistory, Prediction } from "../api/types";
import { AreaChart } from "../components/charts";
import { HealthBadge } from "../components/HealthBadge";
import { Async, Card, Change } from "../components/ui";
import { date, labelClass, pct, price } from "../lib/format";
import { ScoreRing } from "./Recommendations";

const HORIZON_LABEL: Record<number, string> = { 1: "Next day", 5: "1 Week", 20: "1 Month", 63: "3 Months", 126: "6 Months", 252: "1 Year" };
const TABS = ["Stock Predictions", "Sector Predictions", "Market Predictions"] as const;
type Tab = (typeof TABS)[number];
const PAGE = 12;
const VOL_SESSIONS = 60;

/** Daily standard deviation of returns over the last `n` points, or null. */
function dailyVol(points: IndexHistory["points"], n = VOL_SESSIONS): number | null {
  const v = points.slice(-(n + 1)).map((p) => p.value);
  if (v.length < 20) return null;
  const r = v.slice(1).map((x, i) => Math.log(x / v[i]));
  const mean = r.reduce((a, b) => a + b, 0) / r.length;
  return Math.sqrt(r.reduce((a, b) => a + (b - mean) ** 2, 0) / (r.length - 1));
}

export function AIPrediction() {
  const [horizon, setHorizon] = useState(5);
  const [tab, setTab] = useState<Tab>("Stock Predictions");
  const preds = usePredictions(horizon);
  // The 1-month model is the strongest; its top band drives the headline confidence.
  const monthly = usePredictions(20);
  const horizons = preds.data?.horizons ?? [5, 20];

  const top = monthly.data?.items.reduce<Prediction | null>((b, r) => ((r.score ?? 0) > (b?.score ?? -1) ? r : b), null);
  const hit = top?.exp_hit ?? null;

  return (
    <>
      <section className="card ai-hero">
        <div className="ai-hero-icon"><BrainCircuit size={44} /></div>
        <div style={{ flex: 1, minWidth: 260 }}>
          <h1 className="page-title" style={{ margin: 0 }}>AI Predictions</h1>
          <div className="muted">
            Nova, our AI model, ranks the 150 most liquid PSX stocks by their chance of beating the
            median stock, using price, volume and technical patterns (since 2003 for the 1-week,
            6-month and 12-month views, since 2014 for the others).
          </div>
        </div>
        <div className="ai-confidence">
          <div style={{ fontWeight: 600, marginBottom: 6 }}>AI Confidence Level</div>
          <div style={{ display: "flex", gap: 12, alignItems: "center" }}>
            <ScoreRing score={hit != null ? hit * 100 : null} />
            <div className="small">
              <div className="muted">Top-ranked stocks beat the median</div>
              <b className="up">{hit != null ? `${(hit * 100).toFixed(0)}% of the time` : "–"}</b>
              <div className="muted">1-month horizon, historical tests 2018 onward</div>
            </div>
          </div>
        </div>
      </section>

      <div className="grid row-2 mt">
        <IndexOutlook />
        <Card title="Top AI Predictions" right={<span className="small muted">{HORIZON_LABEL[horizon]} · {preds.data && date(preds.data.as_of)}</span>}>
          <Async query={preds} height={260}>
            {({ items }) => (
              <table className="compact">
                <tbody>
                  {[...items].sort((a, b) => (b.score ?? 0) - (a.score ?? 0)).slice(0, 6).map((r) => (
                    <tr key={r.symbol}>
                      <td><Link to={`/stocks/${r.symbol}`}><b>{r.symbol}</b></Link></td>
                      <td className="num">PKR {price(r.close)}</td>
                      <td className="num"><Change value={r.exp_return} /></td>
                      <td className="num">{Math.round(r.score ?? 0)}</td>
                      <td><span className={`label-pill ${labelClass(r.label)}`}>{r.label ?? r.signal}</span></td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
          </Async>
          <div className="note">Return = average past return of stocks in the same AI-score band (not a price forecast).</div>
        </Card>
      </div>

      <section className="card mt">
        <div className="tab-bar">
          <div className="pill-tabs">
            {TABS.map((t) => <button key={t} className={t === tab ? "on" : ""} onClick={() => setTab(t)}>{t}</button>)}
          </div>
          {tab !== "Market Predictions" && (
            <div className="pill-tabs">
              {horizons.map((h) => (
                <button key={h} className={h === horizon ? "on" : ""} onClick={() => setHorizon(h)}>{HORIZON_LABEL[h] ?? `${h}D`}</button>
              ))}
            </div>
          )}
        </div>
        {tab === "Stock Predictions" && <Async query={preds} height={400}>{({ items }) => <StockTable items={items} />}</Async>}
        {tab === "Sector Predictions" && <Async query={preds} height={400}>{({ items }) => <SectorTable items={items} />}</Async>}
        {tab === "Market Predictions" && <MarketTable />}
      </section>
    </>
  );
}

function IndexOutlook() {
  const chart = useIndexChart("KSE100", "6M");
  return (
    <Card title={<span style={{ display: "inline-flex", gap: 8, alignItems: "center" }}><ChartLine size={18} /> KSE-100 Outlook</span>}>
      <Async query={chart} height={300}>
        {(h) => {
          const last = h.points[h.points.length - 1];
          const vol = dailyVol(h.points);
          return (
            <>
              <div className="outlook-stats">
                <div><div className="small muted">Last close ({date(last.date)})</div><b>{price(last.value)}</b></div>
                {vol != null && (
                  <div>
                    <div className="small muted">Typical next-session range (±1σ)</div>
                    <b>{price(last.value * Math.exp(-vol))} – {price(last.value * Math.exp(vol))}</b>
                  </div>
                )}
                {vol != null && <div><div className="small muted">Daily volatility (60 sessions)</div><b>{pct(vol, 2, false)}</b></div>}
              </div>
              <AreaChart data={h.points.map((p) => ({ date: p.date, value: p.value }))} height={220} precision={0} />
              <div className="note">
                The range comes from recent volatility, not a direction forecast: our models rank stocks
                against each other and do not predict the index.
              </div>
            </>
          );
        }}
      </Async>
    </Card>
  );
}

function StockTable({ items }: { items: Prediction[] }) {
  const [page, setPage] = useState(1);
  const rows = useMemo(() => [...items].sort((a, b) => (b.score ?? 0) - (a.score ?? 0)), [items]);
  const pages = Math.ceil(rows.length / PAGE);
  const shown = rows.slice((page - 1) * PAGE, page * PAGE);
  return (
    <>
      <div style={{ overflowX: "auto" }}>
        <table>
          <thead>
            <tr>
              <th>Stock</th><th>Sector</th><th className="num">Current Price</th><th className="num">Hist. Return</th>
              <th className="num">Target</th><th>AI Score</th><th>AI Signal</th>
              <th title="From State Bank financial data, compared with the same sector. Not part of the AI signal.">Company Health</th>
              <th>Action</th>
            </tr>
          </thead>
          <tbody>
            {shown.map((r) => (
              <tr key={r.symbol}>
                <td><b>{r.symbol}</b><div className="small muted">{r.company_name}</div></td>
                <td className="muted">{r.sector}</td>
                <td className="num">PKR {price(r.close)}</td>
                <td className="num"><Change value={r.exp_return} /></td>
                <td className="num">{r.target != null ? price(r.target) : "–"}</td>
                <td><ScoreRing score={r.score} /></td>
                <td><span className={`label-pill ${labelClass(r.label)}`}>{r.label ?? r.signal}</span></td>
                <td><HealthBadge s={r.health} symbol={r.symbol} year={r.health_year} /></td>
                <td><Link className="btn-view" to={`/stocks/${r.symbol}`}>View</Link></td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <div className="pager">
        <span className="small muted">Showing {(page - 1) * PAGE + 1}-{Math.min(page * PAGE, rows.length)} of {rows.length} stocks</span>
        <div style={{ display: "flex", gap: 4 }}>
          {Array.from({ length: pages }, (_, i) => i + 1).map((p) => (
            <button key={p} className={p === page ? "on" : ""} onClick={() => setPage(p)}>{p}</button>
          ))}
        </div>
      </div>
    </>
  );
}

function SectorTable({ items }: { items: Prediction[] }) {
  const rows = useMemo(() => {
    const groups = new Map<string, Prediction[]>();
    for (const r of items) groups.set(r.sector ?? "Other", [...(groups.get(r.sector ?? "Other") ?? []), r]);
    return [...groups.entries()].map(([sector, g]) => {
      const avg = (f: (r: Prediction) => number | null) => {
        const v = g.map(f).filter((x): x is number => x != null);
        return v.length ? v.reduce((a, b) => a + b, 0) / v.length : null;
      };
      const best = g.reduce((b, r) => ((r.score ?? 0) > (b.score ?? 0) ? r : b));
      return {
        sector, stocks: g.length, score: avg((r) => r.score), ret: avg((r) => r.exp_return), best,
        buys: g.filter((r) => r.signal === "BUY").length, sells: g.filter((r) => r.signal === "SELL").length,
      };
    }).sort((a, b) => (b.score ?? 0) - (a.score ?? 0));
  }, [items]);
  return (
    <div style={{ overflowX: "auto" }}>
      <table>
        <thead>
          <tr>
            <th>Sector</th><th className="num">Stocks rated</th><th>Avg AI Score</th><th className="num">Hist. Return</th>
            <th className="num">Buy / Sell</th><th>Top pick</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((s) => (
            <tr key={s.sector}>
              <td><b>{s.sector}</b></td>
              <td className="num">{s.stocks}</td>
              <td><ScoreRing score={s.score} /></td>
              <td className="num"><Change value={s.ret} /></td>
              <td className="num"><span className="up">{s.buys}</span> / <span className="down">{s.sells}</span></td>
              <td><Link to={`/stocks/${s.best.symbol}`}>{s.best.symbol}</Link> <span className={`label-pill ${labelClass(s.best.label)}`}>{s.best.label}</span></td>
            </tr>
          ))}
        </tbody>
      </table>
      <div className="note">Sectors are compared by the average AI score of their liquid stocks; a sector with one stock is less reliable.</div>
    </div>
  );
}

const MARKET_CODES = ["KSE100", "KSE30", "KMI30", "ALLSHR"];

function MarketTable() {
  const cards = useIndices();
  return (
    <>
      <div style={{ overflowX: "auto" }}>
        <table>
          <thead>
            <tr>
              <th>Index</th><th className="num">Last</th><th className="num">1D</th><th className="num">Daily volatility</th>
              <th className="num">Next session (±1σ)</th><th className="num">Next week (±1σ)</th>
            </tr>
          </thead>
          <tbody>
            {MARKET_CODES.map((c) => <MarketRow key={c} code={c} name={cards.data?.find((x) => x.code === c)?.name ?? c} />)}
          </tbody>
        </table>
      </div>
      <div className="note">Ranges come from the last {VOL_SESSIONS} sessions' volatility: about two days in three stay inside them. They are not direction forecasts.</div>
    </>
  );
}

function MarketRow({ code, name }: { code: string; name: string }) {
  const h = useIndexChart(code, "6M");
  const pts = h.data?.points ?? [];
  if (!pts.length) return <tr><td>{name}</td><td colSpan={5} className="muted">{h.isLoading ? "Loading…" : "No data"}</td></tr>;
  const last = pts[pts.length - 1].value, prev = pts[pts.length - 2]?.value;
  const vol = dailyVol(pts);
  const band = (k: number) => (vol == null ? "–" : `${price(last * Math.exp(-vol * Math.sqrt(k)))} – ${price(last * Math.exp(vol * Math.sqrt(k)))}`);
  return (
    <tr>
      <td><b>{name}</b></td>
      <td className="num">{price(last)}</td>
      <td className="num"><Change value={prev ? last / prev - 1 : null} /></td>
      <td className="num">{vol != null ? pct(vol, 2, false) : "–"}</td>
      <td className="num">{band(1)}</td>
      <td className="num">{band(5)}</td>
    </tr>
  );
}
