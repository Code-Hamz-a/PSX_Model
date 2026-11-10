import type { LucideIcon } from "lucide-react";
import {
  Briefcase, Car, Cpu, Factory, FlaskConical, Fuel, Landmark, Layers, Pill, Scale, ShieldCheck, Shirt, Sprout,
  TrendingDown, TrendingUp, UtensilsCrossed, Wrench, Zap,
} from "lucide-react";
import { type ReactNode, useMemo, useState } from "react";
import { Link } from "react-router-dom";
import { useSectors } from "../api/hooks";
import type { SectorRow } from "../api/types";
import { SignedBarChart, Sparkline } from "../components/charts";
import { Async, Card, Change } from "../components/ui";
import { Donut } from "../components/widgets";
import { compact, date, pct } from "../lib/format";

type Period = "change_pct" | "ret_1w" | "ret_1m" | "ret_3m" | "ret_6m" | "ret_1y";
const PERIODS: Record<Period, string> = {
  change_pct: "1D", ret_1w: "1W", ret_1m: "1M", ret_3m: "3M", ret_6m: "6M", ret_1y: "1Y",
};
// Top / bottom sector cards ignore tiny sectors, where one stock is the whole "median".
const MIN_STOCKS = 3;
const CHART_SECTORS = 12;
const DONUT_COLORS = ["#16a34a", "#3b82f6", "#f59e0b", "#a855f7", "#06b6d4", "#ef4444", "#64748b"];

const ICONS: Array<[RegExp, LucideIcon]> = [
  [/bank|modaraba|leasing|invest/i, Landmark],
  [/cement|glass|ceramic|paper/i, Factory],
  [/oil|gas|refinery/i, Fuel],
  [/fertili[sz]er|sugar|agri/i, Sprout],
  [/technology|communication/i, Cpu],
  [/power|energy/i, Zap],
  [/automobile|auto|transport/i, Car],
  [/pharma/i, Pill],
  [/textile|synthetic|woollen|jute|leather/i, Shirt],
  [/food|tobacco|vanaspati/i, UtensilsCrossed],
  [/chemical/i, FlaskConical],
  [/engineering|cable|electrical/i, Wrench],
  [/insurance/i, ShieldCheck],
  [/real estate|property/i, Layers],
];
/** "Oil & Gas Exploration Companies" -> "Oil & Gas Exploration" for chart labels and cards. */
const shortSector = (name: string) =>
  name.replace(/ \/ .*$/, "").replace(/ (Companies|Products|& Distribution)$/, "").replace(/ & Allied Industries$/, "");

const sectorIcon = (name: string) => ICONS.find(([re]) => re.test(name))?.[1] ?? Briefcase;

export function Sectors() {
  const sectors = useSectors();
  const [period, setPeriod] = useState<Period>("change_pct");

  return (
    <>
      <div className="page-head">
        <div>
          <h1 className="page-title">Sectors Performance</h1>
          <div className="page-sub">Track the performance of all sectors listed on PSX</div>
        </div>
        <div className="pill-tabs">
          {(Object.keys(PERIODS) as Period[]).map((p) => (
            <button key={p} className={p === period ? "on" : ""} onClick={() => setPeriod(p)}>{PERIODS[p]}</button>
          ))}
        </div>
      </div>
      <Async query={sectors} height={500}>
        {({ as_of, items }) => <SectorsView items={items} asOf={as_of} period={period} />}
      </Async>
    </>
  );
}

function SectorsView({ items, asOf, period }: { items: SectorRow[]; asOf: string; period: Period }) {
  const label = PERIODS[period];
  const withValue = items.filter((s) => s[period] != null);
  const ranked = withValue.filter((s) => s.stocks >= MIN_STOCKS).sort((a, b) => (b[period] as number) - (a[period] as number));
  const best = ranked[0], worst = ranked[ranked.length - 1];
  const up = withValue.filter((s) => (s[period] as number) > 0).length;
  const down = withValue.filter((s) => (s[period] as number) < 0).length;
  const flat = withValue.length - up - down;
  const avg = withValue.length ? withValue.reduce((t, s) => t + (s[period] as number), 0) / withValue.length : null;

  const bySize = [...items].sort((a, b) => (b.market_cap ?? 0) - (a.market_cap ?? 0));
  const chart = bySize
    .slice(0, CHART_SECTORS)
    .filter((s) => s[period] != null)
    .map((s) => ({ label: shortSector(s.sector), value: s[period] as number }))
    .sort((a, b) => b.value - a.value);

  return (
    <>
      <div className="grid stats">
        <SummaryCard icon={TrendingUp} tone="up" label="Top Gaining Sector" value={best ? shortSector(best.sector) : "–"}
          sub={best && <Change value={best[period]} />} />
        <SummaryCard icon={TrendingDown} tone="down" label="Top Losing Sector" value={worst ? shortSector(worst.sector) : "–"}
          sub={worst && <Change value={worst[period]} />} />
        <SummaryCard icon={Layers} tone="accent" label="Total Sectors" value={String(items.length)}
          sub={<span className="muted">with trades in the last 20 sessions</span>} />
        <SummaryCard icon={Scale} tone={avg != null && avg < 0 ? "down" : "up"} label={`Average Change (${label})`}
          value={pct(avg)} sub={<span className="muted">mean of sector medians</span>} />
        <div className="card">
          <div className="stat-label">Market Breadth ({label})</div>
          <div className="breadth-split">
            <div><b className="up">{up}</b><span className="small muted">Up</span></div>
            <div><b className="down">{down}</b><span className="small muted">Down</span></div>
            <div><b>{flat}</b><span className="small muted">Flat</span></div>
          </div>
          <div className="breadth-bar">
            <div className="up-bg" style={{ flex: up }} /><div className="down-bg" style={{ flex: down }} />
            <div className="flat-bg" style={{ flex: flat }} />
          </div>
        </div>
      </div>

      <div className="grid row-sectors mt">
        <Card title={`Sector Performance (${label})`} right={<span className="small muted">{CHART_SECTORS} largest sectors by market cap</span>}>
          <SignedBarChart data={chart} format={(v) => pct(v, 1)} rowHeight={30} labelWidth={170} />
        </Card>
        <Card title="Sectors Distribution" right={<span className="small muted">by market cap</span>}>
          <Distribution items={bySize} />
        </Card>
      </div>

      <Card className="mt" title="Sectors Summary" right={<span className="small muted">Median stock return per sector · as of {date(asOf)}</span>}>
        <div style={{ overflowX: "auto" }}><SectorTable items={items} period={period} /></div>
      </Card>
    </>
  );
}

export function SummaryCard({ icon: Icon, tone, label, value, sub }: {
  icon: LucideIcon; tone: "up" | "down" | "accent"; label: string; value: string; sub?: ReactNode;
}) {
  return (
    <div className="card summary-card">
      <div className={`summary-icon ${tone}`}><Icon size={18} /></div>
      <div style={{ minWidth: 0 }}>
        <div className="stat-label">{label}</div>
        <div className="summary-value" title={value}>{value}</div>
        {sub && <div className="stat-sub">{sub}</div>}
      </div>
    </div>
  );
}

function Distribution({ items }: { items: SectorRow[] }) {
  const sized = items.filter((s) => s.market_cap);
  const total = sized.reduce((t, s) => t + (s.market_cap as number), 0);
  const top = sized.slice(0, DONUT_COLORS.length - 1);
  const rest = total - top.reduce((t, s) => t + (s.market_cap as number), 0);
  const parts = [
    ...top.map((s, i) => ({ label: s.sector, value: s.market_cap as number, color: DONUT_COLORS[i] })),
    { label: "Others", value: rest, color: DONUT_COLORS[DONUT_COLORS.length - 1] },
  ];
  return (
    <div className="distribution">
      <Donut parts={parts} center={compact(total)} sub="Market cap" />
      <ul className="legend-list">
        {parts.map((p) => (
          <li key={p.label}>
            <span className="dot" style={{ background: p.color }} />
            <span className="legend-name" title={p.label}>{shortSector(p.label)}</span>
            <b>{pct(p.value / total, 1, false)}</b>
          </li>
        ))}
      </ul>
    </div>
  );
}

type SortKey = Period | "ret_ytd" | "market_cap" | "sector";

function SectorTable({ items, period }: { items: SectorRow[]; period: Period }) {
  const [sort, setSort] = useState<SortKey | null>(null);
  const key = sort ?? period;
  const rows = useMemo(() => [...items].sort((a, b) => {
    if (key === "sector") return a.sector.localeCompare(b.sector);
    return (b[key] ?? -Infinity) - (a[key] ?? -Infinity);
  }), [items, key]);

  const head = (k: SortKey, text: string, cls = "num") => (
    <th className={`${cls} sortable${key === k ? " on" : ""}`} onClick={() => setSort(k)}>{text}</th>
  );
  return (
    <table className="sector-table">
      <thead>
        <tr>
          {head("sector", "Sector", "")}
          {head("change_pct", "1D")}{head("ret_1w", "1W")}{head("ret_1m", "1M")}{head("ret_3m", "3M")}
          {head("ret_ytd", "YTD")}
          <th className="num">Adv / Dec (1D)</th>
          {head("market_cap", "Market Cap")}
          <th>Best today</th>
          <th className="num">Trend (30D)</th>
        </tr>
      </thead>
      <tbody>
        {rows.map((s) => {
          const Icon = sectorIcon(s.sector);
          return (
            <tr key={s.sector}>
              <td>
                <div className="sector-name">
                  <span className="sector-icon"><Icon size={16} /></span>
                  <div>
                    <b>{s.sector}</b>
                    <div className="small muted">{s.stocks} stocks</div>
                  </div>
                </div>
              </td>
              {(["change_pct", "ret_1w", "ret_1m", "ret_3m", "ret_ytd"] as const).map((p) => (
                <td key={p} className="num"><Change value={s[p]} digits={1} /></td>
              ))}
              <td className="num"><span className="up">{s.advancers}</span> / <span className="down">{s.decliners}</span></td>
              <td className="num">{s.market_cap ? compact(s.market_cap) : "–"}</td>
              <td>{s.best_symbol && <><Link to={`/stocks/${s.best_symbol}`}>{s.best_symbol}</Link> <Change value={s.best_change} digits={1} /></>}</td>
              <td className="num"><Sparkline data={s.trend} width={96} height={30} /></td>
            </tr>
          );
        })}
      </tbody>
    </table>
  );
}
