import {
  Building2, Car, Cpu, Droplets, Factory, FlaskConical, Flame, Fuel, Landmark, Pill, ShieldCheck, Shirt, Sprout, Wheat,
  Zap, type LucideIcon,
} from "lucide-react";
import { useMemo, useState } from "react";
import { useNavigate } from "react-router-dom";
import { useScreener } from "../api/hooks";
import type { ScreenerRow } from "../api/types";
import { HeatMapChart, heatColor, type HeatCell } from "../components/charts";
import { Async, Card, Segmented } from "../components/ui";
import { date, pct } from "../lib/format";

type Period = "change_pct" | "ret_1w" | "ret_1m" | "ret_3m" | "ret_1y";
const PERIODS: Record<Period, { label: string; maxAbs: number }> = {
  change_pct: { label: "1D", maxAbs: 0.05 },
  ret_1w: { label: "1W", maxAbs: 0.1 },
  ret_1m: { label: "1M", maxAbs: 0.2 },
  ret_3m: { label: "3M", maxAbs: 0.3 },
  ret_1y: { label: "1Y", maxAbs: 0.6 },
};
type View = "sectors" | "stocks";
const TOP_N = 150;
const SECTOR_CARDS = 12;
const STOCKS_PER_SECTOR = 6;

const SECTOR_ICONS: Array<[string, LucideIcon]> = [
  ["Bank", Landmark], ["Exploration", Droplets], ["Marketing", Fuel], ["Refinery", Flame], ["Cement", Factory],
  ["Textile", Shirt], ["Power", Zap], ["Fertilizer", Sprout], ["Technology", Cpu], ["Pharma", Pill],
  ["Automobile", Car], ["Chemical", FlaskConical], ["Food", Wheat], ["Insurance", ShieldCheck],
];
const sectorIcon = (s: string) => SECTOR_ICONS.find(([k]) => s.includes(k))?.[1] ?? Building2;

// Bottom strip, as in the design.
const STRIP: Array<[string, string]> = [
  ["Oil & Gas Exploration Companies", "Oil & Gas"], ["Commercial Banks", "Banks"], ["Power Generation & Distribution", "Power"],
  ["Cement", "Cement"], ["Automobile Assembler", "Auto"], ["Pharmaceuticals", "Pharma"], ["Textile Composite", "Textile"],
  ["Technology & Communication", "Technology"],
];

const median = (xs: number[]) => {
  if (!xs.length) return null;
  const s = [...xs].sort((a, b) => a - b);
  const m = Math.floor(s.length / 2);
  return s.length % 2 ? s[m] : (s[m - 1] + s[m]) / 2;
};

interface SectorGroup { sector: string; value: number; change: number | null; stocks: ScreenerRow[] }

function groupSectors(rows: ScreenerRow[], period: Period): SectorGroup[] {
  const by = new Map<string, ScreenerRow[]>();
  for (const r of rows.filter((x) => (x.traded_value_20 ?? 0) > 0)) by.set(r.sector, [...(by.get(r.sector) ?? []), r]);
  return [...by].map(([sector, list]) => ({
    sector,
    value: list.reduce((a, r) => a + (r.traded_value_20 ?? 0), 0),
    // Median member, as on the Sectors page: one speculative stock cannot swing the sector.
    change: median(list.map((r) => r[period]).filter((v): v is number => v != null)),
    stocks: [...list].sort((a, b) => (b.traded_value_20 ?? 0) - (a.traded_value_20 ?? 0)),
  })).sort((a, b) => b.value - a.value);
}

function SectorCard({ g, period, maxAbs }: { g: SectorGroup; period: Period; maxAbs: number }) {
  const navigate = useNavigate();
  const Icon = sectorIcon(g.sector);
  const tone = g.change == null ? "var(--border)" : g.change >= 0 ? "var(--up)" : "var(--down)";
  return (
    <div className="card" style={{ borderColor: tone, padding: 12 }}>
      <div style={{ display: "flex", alignItems: "center", gap: 8, marginBottom: 10 }}>
        <Icon size={16} />
        <b style={{ flex: 1, overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }} title={g.sector}>{g.sector}</b>
        <span className={g.change == null ? "muted" : g.change >= 0 ? "up" : "down"}>{pct(g.change)}</span>
      </div>
      <div className="grid" style={{ gridTemplateColumns: "repeat(3, minmax(0, 1fr))", gap: 6 }}>
        {g.stocks.slice(0, STOCKS_PER_SECTOR).map((s) => (
          <button key={s.symbol} onClick={() => navigate(`/stocks/${s.symbol}`)} title={s.company_name ?? s.symbol}
            style={{ background: heatColor(s[period], maxAbs), border: 0, borderRadius: 8, padding: "10px 4px", color: "#fff" }}>
            <div style={{ fontWeight: 700, fontSize: 13 }}>{s.symbol}</div>
            <div className="small">{pct(s[period])}</div>
          </button>
        ))}
      </div>
    </div>
  );
}

function SectorStrip({ groups, period }: { groups: SectorGroup[]; period: Period }) {
  return (
    <Card title={`Sector Performance (${PERIODS[period].label})`}>
      <div className="grid" style={{ gridTemplateColumns: "repeat(auto-fit, minmax(110px, 1fr))", gap: 8 }}>
        {STRIP.map(([sector, label]) => {
          const g = groups.find((x) => x.sector === sector);
          const Icon = sectorIcon(sector);
          const tone = g?.change == null ? "var(--border)" : g.change >= 0 ? "var(--up)" : "var(--down)";
          return (
            <div key={sector} className="sector-tile" style={{ borderColor: tone }}>
              <Icon size={18} />
              <div className="small" style={{ marginTop: 4 }}>{label}</div>
              <div className={`small ${g?.change == null ? "muted" : g.change >= 0 ? "up" : "down"}`}>{pct(g?.change)}</div>
            </div>
          );
        })}
      </div>
    </Card>
  );
}

function StocksTreemap({ rows, period }: { rows: ScreenerRow[]; period: Period }) {
  const navigate = useNavigate();
  const data = useMemo(() => {
    const top = rows.filter((r) => (r.traded_value_20 ?? 0) > 0)
      .sort((a, b) => (b.traded_value_20 ?? 0) - (a.traded_value_20 ?? 0)).slice(0, TOP_N);
    const bySector = new Map<string, HeatCell[]>();
    for (const r of top) bySector.set(r.sector, [...(bySector.get(r.sector) ?? []), { name: r.symbol, size: r.traded_value_20 ?? 0, change: r[period] }]);
    return [...bySector].map(([name, children]) => ({ name, children }));
  }, [rows, period]);
  return <HeatMapChart data={data} maxAbs={PERIODS[period].maxAbs} format={(v) => pct(v, 1)} onSelect={(s) => navigate(`/stocks/${s}`)} />;
}

export function HeatMap({ embedded = false }: { embedded?: boolean }) {
  const screener = useScreener();
  const [view, setView] = useState<View>("sectors");
  const [period, setPeriod] = useState<Period>("change_pct");
  const groups = useMemo(() => groupSectors(screener.data?.items ?? [], period), [screener.data, period]);
  const { maxAbs } = PERIODS[period];

  return (
    <>
      <div style={{ display: "flex", alignItems: "center", gap: 12, flexWrap: "wrap", marginBottom: 14 }}>
        <div className="logo-mini" style={{ background: "var(--brand)" }}>PSX</div>
        <div style={{ flex: 1, minWidth: 200 }}>
          {embedded ? <h3>Market Heat Map</h3> : <h1 className="page-title" style={{ marginBottom: 0 }}>Market Heat Map</h1>}
          <div className="small muted">
            See at a glance how every sector is performing{screener.data && <> · as of {date(screener.data.as_of)}</>}
          </div>
        </div>
        <div className="pill-tabs">
          {(["sectors", "stocks"] as View[]).map((v) => (
            <button key={v} className={view === v ? "on" : ""} onClick={() => setView(v)}>{v === "sectors" ? "Sectors" : "Stocks"}</button>
          ))}
        </div>
        <Segmented options={Object.keys(PERIODS) as Period[]} value={period} onChange={setPeriod} format={(p) => PERIODS[p].label} />
      </div>

      <Async query={screener} height={620}>
        {(s) => view === "sectors" ? (
          <>
            <div className="grid cols-3">
              {groups.slice(0, SECTOR_CARDS).map((g) => <SectorCard key={g.sector} g={g} period={period} maxAbs={maxAbs} />)}
            </div>
            <div className="note">
              The {SECTOR_CARDS} most traded sectors; in each, the {STOCKS_PER_SECTOR} most traded stocks. Sector change = median member.
            </div>
            <div className="mt"><SectorStrip groups={groups} period={period} /></div>
          </>
        ) : (
          <Card>
            <StocksTreemap rows={s.items} period={period} />
            <div className="note">The {TOP_N} most traded stocks grouped by sector; box size = average daily traded value (20 days).</div>
          </Card>
        )}
      </Async>

      <div style={{ display: "flex", gap: 4, alignItems: "center", marginTop: 10 }} className="small muted">
        {PERIODS[period].label}:
        {[-1, -0.5, -0.2, 0, 0.2, 0.5, 1].map((t) => (
          <span key={t} style={{ background: heatColor(t * maxAbs, maxAbs), padding: "2px 8px", borderRadius: 4, color: "#fff" }}>{pct(t * maxAbs, 0)}</span>
        ))}
      </div>
    </>
  );
}
