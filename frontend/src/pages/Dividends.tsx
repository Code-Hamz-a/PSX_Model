import { CalendarCheck, Coins, Layers, Percent, ShieldCheck, TrendingUp, TriangleAlert } from "lucide-react";
import { useMemo, useState } from "react";
import { Link } from "react-router-dom";
import { useDividends } from "../api/hooks";
import type { DividendRow } from "../api/types";
import { SignedBarChart } from "../components/charts";
import { Async, Card, Change } from "../components/ui";
import { compact, date, labelClass, pct, price } from "../lib/format";
import { ScoreRing } from "./Recommendations";
import { SummaryCard } from "./Sectors";
import { PageHeader } from "./Settings";

const HORIZON_LABEL: Record<number, string> = { 1: "Next day", 5: "1 Week", 20: "1 Month", 63: "3 Months", 126: "6 Months", 252: "1 Year" };
const AI_FILTERS = ["All", "Buy", "Hold", "Sell", "Not rated"] as const;
type AIFilter = (typeof AI_FILTERS)[number];
type Tab = "Companies" | "Sectors";
type SortKey = "yield_ttm" | "avg_yield_5y" | "dps_ttm" | "years_paid_5y" | "score";

const PAGE = 15;
const LIQUID_VALUE = 10_000_000; // Rs per day, 20-session average
const STEADY_YEARS = 5;
// Sector cards and the chart ignore sectors with fewer payers: one stock is not a sector's yield.
const MIN_SECTOR_PAYERS = 3;
const CHART_SECTORS = 12;

const median = (v: number[]) => {
  if (!v.length) return null;
  const s = [...v].sort((a, b) => a - b), m = Math.floor(s.length / 2);
  return s.length % 2 ? s[m] : (s[m - 1] + s[m]) / 2;
};

export function Dividends() {
  const query = useDividends();
  const [tab, setTab] = useState<Tab>(() => (new URLSearchParams(window.location.search).get("tab") === "sectors" ? "Sectors" : "Companies"));
  const [chosen, setChosen] = useState<number | null>(null);
  const [showAI, setShowAI] = useState(false);

  return (
    <>
      <PageHeader icon={Coins} title="PSX Top Dividend Companies" sub="Highest dividend payers of the last 12 months, ranked from PSX market data (not an AI ranking)" />
      <Async query={query} height={500}>
        {({ as_of, items, horizons }) => {
          // A longer horizon suits dividend investors, so default to the longest available.
          const horizon = chosen != null && horizons.includes(chosen) ? chosen : horizons[horizons.length - 1];
          return (
            <>
              <Summary items={items} />
              <div className="tab-bar mt">
                <div className="pill-tabs">
                  {(["Companies", "Sectors"] as Tab[]).map((t) => <button key={t} className={t === tab ? "on" : ""} onClick={() => setTab(t)}>{t}</button>)}
                </div>
                <div className="filter-row" style={{ marginBottom: 0 }}>
                  {showAI && horizons.length > 0 && (
                    <div className="pill-tabs" title="Horizon of the AI signal">
                      {horizons.map((h) => <button key={h} className={h === horizon ? "on" : ""} onClick={() => setChosen(h)}>{HORIZON_LABEL[h] ?? `${h}D`}</button>)}
                    </div>
                  )}
                  <label className="small"><input type="checkbox" checked={showAI} onChange={(e) => setShowAI(e.target.checked)} /> Show AI signal</label>
                </div>
              </div>
              {tab === "Companies"
                ? <CompanyTable items={items} horizon={showAI ? horizon : undefined} />
                : <SectorView items={items} horizon={showAI ? horizon : undefined} />}
              <div className="note">
                Data as of {date(as_of)}. The list and its order come only from PSX daily market data; no AI is involved.
                Amounts are worked out from PSX's price adjustment on each ex-date (not PSX's declared-payout table) and
                restated for later bonus, split or right issues. Ex-dates that also carry a bonus or right are not counted in
                the amount, because the cash part cannot be separated. Past dividends do not guarantee future ones.
                {showAI && " The AI predicts price performance against other stocks and does not use dividends as an input, so a high yield and a BUY signal are two separate views."}
              </div>
            </>
          );
        }}
      </Async>
    </>
  );
}

function Summary({ items }: { items: DividendRow[] }) {
  const top = items[0];
  const steady = items.filter((r) => r.years_paid_5y >= STEADY_YEARS).length;
  const sectors = sectorRows(items, null).filter((s) => s.payers >= MIN_SECTOR_PAYERS);
  const best = [...sectors].sort((a, b) => (b.yield ?? 0) - (a.yield ?? 0))[0];
  return (
    <div className="grid stats">
      <SummaryCard icon={TrendingUp} tone="up" label="Highest Yield" value={top ? top.symbol : "–"} sub={top && <span className="up">{pct(top.yield_ttm, 1, false)}</span>} />
      <SummaryCard icon={Percent} tone="accent" label="Median Yield" value={pct(median(items.map((r) => r.yield_ttm)), 1, false)} sub={<span className="muted">of all payers</span>} />
      <SummaryCard icon={Coins} tone="accent" label="Paying Companies" value={String(items.length)} sub={<span className="muted">in the last 12 months</span>} />
      <SummaryCard icon={ShieldCheck} tone="up" label="Steady Payers" value={String(steady)} sub={<span className="muted">paid in all of the last 5 years</span>} />
      <SummaryCard icon={Layers} tone="up" label="Top Yield Sector" value={best?.sector ?? "–"} sub={best && <span className="up">{pct(best.yield, 1, false)} median</span>} />
    </div>
  );
}

function CompanyTable({ items, horizon }: { items: DividendRow[]; horizon: number | undefined }) {
  const [sector, setSector] = useState("");
  const [ai, setAi] = useState<AIFilter>("All");
  const [steadyOnly, setSteadyOnly] = useState(false);
  const [liquidOnly, setLiquidOnly] = useState(false);
  const [chosenSort, setSort] = useState<SortKey>("yield_ttm");
  const [page, setPage] = useState(1);

  const showAI = horizon != null;
  const sort = !showAI && chosenSort === "score" ? "yield_ttm" : chosenSort;
  const score =(r: DividendRow) => (horizon != null ? r.signals[horizon]?.score ?? null : null);
  const label = (r: DividendRow) => (horizon != null ? r.signals[horizon]?.label ?? null : null);
  const sectors = useMemo(() => [...new Set(items.map((r) => r.sector))].sort(), [items]);

  const rows = items
    .filter((r) => !sector || r.sector === sector)
    .filter((r) => !steadyOnly || r.years_paid_5y >= STEADY_YEARS)
    .filter((r) => !liquidOnly || r.traded_value_20 >= LIQUID_VALUE)
    .filter((r) => !showAI || ai === "All" || (ai === "Not rated" ? label(r) == null : label(r)?.includes(ai)))
    .sort((a, b) => (sort === "score" ? (score(b) ?? -1) - (score(a) ?? -1) : b[sort] - a[sort]));
  const pages = Math.max(1, Math.ceil(rows.length / PAGE));
  const current = Math.min(page, pages);
  const shown = rows.slice((current - 1) * PAGE, current * PAGE);
  const head = (key: SortKey, text: string, cls = "num") => (
    <th className={`${cls} sortable${sort === key ? " on" : ""}`} onClick={() => { setSort(key); setPage(1); }}>{text}</th>
  );

  return (
    <section className="card">
      <div className="filter-row">
        <select value={sector} onChange={(e) => { setSector(e.target.value); setPage(1); }}>
          <option value="">All sectors</option>
          {sectors.map((s) => <option key={s}>{s}</option>)}
        </select>
        {showAI && (
          <select value={ai} onChange={(e) => { setAi(e.target.value as AIFilter); setPage(1); }} aria-label="AI signal">
            {AI_FILTERS.map((f) => <option key={f} value={f}>{f === "All" ? "All AI signals" : `AI: ${f}`}</option>)}
          </select>
        )}
        <label className="small"><input type="checkbox" checked={steadyOnly} onChange={(e) => { setSteadyOnly(e.target.checked); setPage(1); }} /> Paid in all 5 years</label>
        <label className="small"><input type="checkbox" checked={liquidOnly} onChange={(e) => { setLiquidOnly(e.target.checked); setPage(1); }} /> Liquid only (Rs 1 crore+ a day)</label>
      </div>
      <div style={{ overflowX: "auto" }}>
        <table className="sector-table">
          <thead>
            <tr>
              <th>#</th><th>Company</th><th>Sector</th><th className="num">Price</th>
              {head("yield_ttm", "Yield (12M)")}{head("dps_ttm", "Dividend (12M)")}
              <th className="num">Last dividend</th>
              {head("avg_yield_5y", "Avg yield (5Y)")}{head("years_paid_5y", "Years paid")}
              {showAI && <>{head("score", "AI Score", "")}<th>AI Signal</th></>}
            </tr>
          </thead>
          <tbody>
            {shown.map((r, i) => (
              <tr key={r.symbol}>
                <td className="muted">{(current - 1) * PAGE + i + 1}</td>
                <td>
                  <Link to={`/stocks/${r.symbol}`} className="sym-cell">
                    <span className="logo-mini">{r.symbol.slice(0, 4)}</span>
                    <span><b>{r.symbol}</b><div className="small muted">{r.company_name}</div></span>
                  </Link>
                </td>
                <td className="small muted">{r.sector}</td>
                <td className="num">{price(r.close)}<div className="small"><Change value={r.change_pct} /></div></td>
                <td className="num">
                  <b className="up">{pct(r.yield_ttm, 1, false)}</b>
                  {r.yield_ttm > 2 * r.avg_yield_5y && (
                    <span className="warn-text" title="Far above its 5-year average: it may include a special payment, or the price has fallen sharply.">
                      {" "}<TriangleAlert size={13} />
                    </span>
                  )}
                </td>
                <td className="num">Rs {price(r.dps_ttm)}<div className="small muted">{r.payments_ttm} payment{r.payments_ttm > 1 ? "s" : ""}</div></td>
                <td className="num" style={{ whiteSpace: "nowrap" }}>Rs {price(r.last_dps)}<div className="small muted"><CalendarCheck size={11} /> {date(r.last_ex_date)}</div></td>
                <td className="num">{pct(r.avg_yield_5y, 1, false)}</td>
                <td className="num"><span className={r.years_paid_5y >= STEADY_YEARS ? "up" : ""}>{r.years_paid_5y}/5</span></td>
                {showAI && (
                  <>
                    <td>{score(r) != null ? <ScoreRing score={score(r)} /> : <span className="small muted">–</span>}</td>
                    <td>{label(r) ? <span className={`label-pill ${labelClass(label(r))}`}>{label(r)}</span> : <span className="small muted">Not rated</span>}</td>
                  </>
                )}
              </tr>
            ))}
            {shown.length === 0 && <tr><td colSpan={11} className="empty">No companies match these filters.</td></tr>}
          </tbody>
        </table>
      </div>
      <div className="pager">
        <span className="small muted">
          Showing {rows.length ? (current - 1) * PAGE + 1 : 0}-{Math.min(current * PAGE, rows.length)} of {rows.length} companies.
          {showAI && ' "Not rated": the AI covers the 150 most liquid stocks only.'}
        </span>
        <div style={{ display: "flex", gap: 4 }}>
          <button disabled={current === 1} onClick={() => setPage(current - 1)}>Prev</button>
          <button className="on">{current}/{pages}</button>
          <button disabled={current === pages} onClick={() => setPage(current + 1)}>Next</button>
        </div>
      </div>
    </section>
  );
}

function sectorRows(items: DividendRow[], horizon: number | null | undefined) {
  const groups = new Map<string, DividendRow[]>();
  for (const r of items) groups.set(r.sector, [...(groups.get(r.sector) ?? []), r]);
  return [...groups.entries()].map(([sector, g]) => {
    const sig = (r: DividendRow) => (horizon != null ? r.signals[horizon] : undefined);
    const rated = g.filter((r) => sig(r));
    return {
      sector, payers: g.length,
      yield: median(g.map((r) => r.yield_ttm)),
      avg5y: median(g.map((r) => r.avg_yield_5y)),
      steady: g.filter((r) => r.years_paid_5y >= STEADY_YEARS).length,
      marketCap: g.reduce((t, r) => t + (r.market_cap ?? 0), 0),
      rated: rated.length,
      score: rated.length ? rated.reduce((t, r) => t + sig(r)!.score, 0) / rated.length : null,
      buys: rated.filter((r) => sig(r)!.label.includes("Buy")).length,
      sells: rated.filter((r) => sig(r)!.label.includes("Sell")).length,
      topYield: g.reduce((b, r) => (r.yield_ttm > b.yield_ttm ? r : b)),
      topAI: rated.length ? rated.reduce((b, r) => (sig(r)!.score > sig(b)!.score ? r : b)) : null,
    };
  });
}

function SectorView({ items, horizon }: { items: DividendRow[]; horizon: number | undefined }) {
  const rows = useMemo(() => sectorRows(items, horizon).sort((a, b) => (b.yield ?? 0) - (a.yield ?? 0)), [items, horizon]);
  const chart = rows.filter((s) => s.payers >= MIN_SECTOR_PAYERS).slice(0, CHART_SECTORS)
    .map((s) => ({ label: s.sector.replace(/ \/ .*$/, "").replace(/ (Companies|Products|& Distribution)$/, ""), value: s.yield ?? 0 }));
  return (
    <>
      <Card title="Median Dividend Yield by Sector" right={<span className="small muted">sectors with {MIN_SECTOR_PAYERS}+ paying companies</span>}>
        <SignedBarChart data={chart} format={(v) => pct(v, 1, false)} rowHeight={30} labelWidth={170} />
      </Card>
      <Card className="mt" title="Sector Summary">
        <div style={{ overflowX: "auto" }}>
          <table className="sector-table">
            <thead>
              <tr>
                <th>Sector</th><th className="num">Payers</th><th className="num">Median yield</th><th className="num">Avg yield (5Y)</th>
                <th className="num">Steady</th><th className="num">Market cap</th>
                {horizon != null && <><th>Avg AI Score</th><th className="num">AI Buy / Sell</th></>}
                <th>Top yield</th>
                {horizon != null && <th>Top AI pick</th>}
              </tr>
            </thead>
            <tbody>
              {rows.map((s) => (
                <tr key={s.sector}>
                  <td><b>{s.sector}</b></td>
                  <td className="num">{s.payers}</td>
                  <td className="num"><b className="up">{pct(s.yield, 1, false)}</b></td>
                  <td className="num">{pct(s.avg5y, 1, false)}</td>
                  <td className="num">{s.steady}</td>
                  <td className="num">{s.marketCap ? compact(s.marketCap) : "–"}</td>
                  {horizon != null && (
                    <>
                      <td>{s.score != null ? <ScoreRing score={s.score} /> : <span className="small muted">Not rated</span>}</td>
                      <td className="num">{s.rated ? <><span className="up">{s.buys}</span> / <span className="down">{s.sells}</span></> : "–"}</td>
                    </>
                  )}
                  <td><Link to={`/stocks/${s.topYield.symbol}`}>{s.topYield.symbol}</Link> <span className="small up">{pct(s.topYield.yield_ttm, 1, false)}</span></td>
                  {horizon != null && <td>{s.topAI ? <Link to={`/stocks/${s.topAI.symbol}`}>{s.topAI.symbol}</Link> : <span className="small muted">–</span>}</td>}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <div className="note">All numbers cover dividend-paying companies only; market cap is their combined size.</div>
      </Card>
    </>
  );
}
