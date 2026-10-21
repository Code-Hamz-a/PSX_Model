import {
  ArrowDown, ArrowUp, BarChart3, Building2, Droplets, Factory, Landmark, RefreshCw, Shirt, Sprout,
  Wallet, Zap, type LucideIcon,
} from "lucide-react";
import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { CartesianGrid, Legend, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import {
  useBreadth, useIndexChart, useIndices, useMarketSummary, useMovers, useOverview, useSectors,
} from "../api/hooks";
import type { IndexCard, Quote, Range } from "../api/types";
import { AreaChart, Sparkline } from "../components/charts";
import { Async, Card, Change, Segmented } from "../components/ui";
import { Donut } from "../components/widgets";
import { compact, date, pct, price, signed, trendClass } from "../lib/format";
import { HeatMap } from "./HeatMap";

type Tab = "summary" | "heatmap" | "movers";

function IndexCards() {
  const indices = useIndices();
  return (
    <Async query={indices} height={92}>
      {(list) => (
        <div className="grid row-4">
          {list.map((ix) => <IndexTile key={ix.code} ix={ix} />)}
        </div>
      )}
    </Async>
  );
}

function IndexTile({ ix }: { ix: IndexCard }) {
  return (
    <Card>
      <div className="index-card">
        <div>
          <div className="stat-label">{ix.name}</div>
          <div className="stat-value">{price(ix.value)}</div>
          <div className={`stat-sub ${trendClass(ix.change)}`}>
            {ix.change >= 0 ? <ArrowUp size={11} /> : <ArrowDown size={11} />} {signed(ix.change)} ({pct(ix.change_pct)})
          </div>
        </div>
        <Sparkline data={ix.spark} width={110} height={40} />
      </div>
    </Card>
  );
}

function BreadthCard() {
  const o = useOverview();
  return (
    <Card title="Market Breadth" right={o.data && <span className="small muted">{date(o.data.as_of)}</span>}>
      <Async query={o} height={150}>
        {({ breadth: b }) => {
          const total = b.advancers + b.decliners + b.unchanged;
          const parts = [
            { label: "Advance", value: b.advancers, color: "var(--up)" },
            { label: "Decline", value: b.decliners, color: "var(--down)" },
            { label: "Unchanged", value: b.unchanged, color: "#94a3b8" },
          ];
          return (
            <div style={{ display: "flex", alignItems: "center", gap: 14 }}>
              <Donut parts={parts} center={total} sub="Total" />
              <div style={{ flex: 1, minWidth: 0 }} className="small">
                {parts.map((p) => (
                  <div key={p.label} style={{ padding: "5px 0" }}>
                    <div><span style={{ color: p.color }}>●</span> {p.label}</div>
                    <div><b>{p.value}</b> <span className="muted">({((p.value / total) * 100).toFixed(1)}%)</span></div>
                  </div>
                ))}
              </div>
            </div>
          );
        }}
      </Async>
    </Card>
  );
}

function TrendCard() {
  const breadth = useBreadth("1M");
  return (
    <Card title="Market Trend" right={<span className="small muted">Last month</span>}>
      <Async query={breadth} height={150}>
        {(d) => (
          <ResponsiveContainer width="100%" height={160}>
            <LineChart data={d} margin={{ top: 4, right: 6, left: -18, bottom: 0 }}>
              <CartesianGrid stroke="var(--border)" vertical={false} />
              <XAxis dataKey="date" tick={{ fill: "var(--muted)", fontSize: 10 }} tickFormatter={(v: string) => v.slice(5)} minTickGap={24} />
              <YAxis tick={{ fill: "var(--muted)", fontSize: 10 }} />
              <Tooltip contentStyle={{ background: "var(--panel)", border: "1px solid var(--border)", borderRadius: 8 }} />
              <Legend iconSize={8} wrapperStyle={{ fontSize: 11 }} />
              <Line isAnimationActive={false} dataKey="advancers" name="Advance" stroke="var(--up)" dot={false} strokeWidth={2} />
              <Line isAnimationActive={false} dataKey="decliners" name="Decline" stroke="var(--down)" dot={false} strokeWidth={2} />
            </LineChart>
          </ResponsiveContainer>
        )}
      </Async>
    </Card>
  );
}

function MiniMovers({ title, rows }: { title: string; rows: Quote[] }) {
  const navigate = useNavigate();
  return (
    <Card title={title} right={<Link to="/market?tab=movers" className="small">See All</Link>}>
      <table className="small">
        <thead><tr><th>Symbol</th><th className="num">Price</th><th className="num">Change</th></tr></thead>
        <tbody>
          {rows.map((q) => (
            <tr key={q.symbol} className="clickable" onClick={() => navigate(`/stocks/${q.symbol}`)}>
              <td><b>{q.symbol}</b></td>
              <td className="num">{price(q.close)}</td>
              <td className="num"><Change value={q.change_pct} /></td>
            </tr>
          ))}
        </tbody>
      </table>
    </Card>
  );
}

function StateTile({ icon: Icon, label, value, change }: {
  icon: LucideIcon; label: string; value: string; change: number | null;
}) {
  return (
    <div className="stat-tile">
      <Icon size={18} />
      <div>
        <div className="small muted">{label}</div>
        <div style={{ fontWeight: 600 }}>{value}</div>
        <div className="small"><Change value={change} /></div>
      </div>
    </div>
  );
}

function MarketStateCard() {
  const s = useMarketSummary();
  return (
    <Card title="Market State" right={s.data && <span className="small muted">vs previous session</span>}>
      <Async query={s} height={80}>
        {(m) => (
          <>
            <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(120px, 1fr))", gap: 14 }}>
              <StateTile icon={Landmark} label="Market Cap" value={`PKR ${compact(m.market_cap.value)}`} change={m.market_cap.change_pct} />
              <StateTile icon={BarChart3} label="Total Volume" value={compact(m.volume.value)} change={m.volume.change_pct} />
              <StateTile icon={Wallet} label="Total Value" value={`PKR ${compact(m.traded_value.value)}`} change={m.traded_value.change_pct} />
              <StateTile icon={Building2} label="Companies Traded" value={String(m.companies_traded.value ?? "–")} change={m.companies_traded.change_pct} />
              <StateTile icon={RefreshCw} label="Turnover Rate" value={m.turnover_pct.value == null ? "–" : `${m.turnover_pct.value.toFixed(2)}%`} change={m.turnover_pct.change_pct} />
            </div>
            <div className="note">Market cap covers {m.market_cap_coverage}.</div>
          </>
        )}
      </Async>
    </Card>
  );
}

const KEY_SECTORS: Array<{ sector: string; label: string; icon: LucideIcon }> = [
  { sector: "Oil & Gas Exploration Companies", label: "Oil & Gas", icon: Droplets },
  { sector: "Commercial Banks", label: "Banks", icon: Landmark },
  { sector: "Fertilizer", label: "Fertilizer", icon: Sprout },
  { sector: "Power Generation & Distribution", label: "Power", icon: Zap },
  { sector: "Cement", label: "Cement", icon: Factory },
  { sector: "Textile Composite", label: "Textile", icon: Shirt },
];

function SectorStrip() {
  const sectors = useSectors();
  return (
    <Card title="Sector Performance" right={<Link to="/sectors" className="small">View All</Link>}>
      <Async query={sectors} height={80}>
        {({ items }) => (
          <div className="sector-tiles">
            {KEY_SECTORS.map(({ sector, label, icon: Icon }) => {
              const s = items.find((i) => i.sector === sector);
              return (
                <div key={sector} className="sector-tile">
                  <Icon size={20} />
                  <div className="small" style={{ marginTop: 4 }}>{label}</div>
                  <div className="small"><Change value={s?.change_pct} /></div>
                </div>
              );
            })}
          </div>
        )}
      </Async>
      <div className="note">Median stock change today in each sector.</div>
    </Card>
  );
}

type MoverTab = "active" | "value" | "gainers" | "losers";
const MOVER_TABS: Record<MoverTab, string> = { active: "Most Active", value: "Total Traded Value", gainers: "Top Gainers", losers: "Top Losers" };

export function MoversCard({ limit = 5 }: { limit?: number }) {
  const [tab, setTab] = useState<MoverTab>("active");
  const movers = useMovers(limit);
  const navigate = useNavigate();
  return (
    <Card title="Market Movers" right={limit <= 5 && <Link to="/market?tab=movers" className="small">View All</Link>}>
      <div style={{ marginBottom: 10 }}>
        <Segmented options={Object.keys(MOVER_TABS) as MoverTab[]} value={tab} onChange={setTab} format={(t) => MOVER_TABS[t]} />
      </div>
      <Async query={movers} height={200}>
        {(m) => (
          <table>
            <thead>
              <tr><th>Symbol</th><th className="num">Price PKR</th><th className="num">Change %</th><th className="num">Volume</th><th className="num">Value</th></tr>
            </thead>
            <tbody>
              {m[tab].map((q) => (
                <tr key={q.symbol} className="clickable" onClick={() => navigate(`/stocks/${q.symbol}`)}>
                  <td><b>{q.symbol}</b></td>
                  <td className="num">{price(q.close)}</td>
                  <td className="num"><Change value={q.change_pct} /></td>
                  <td className="num">{compact(q.volume)}</td>
                  <td className="num">{compact(q.value)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </Async>
      <div className="note">Gainers and losers exclude stocks with fewer than 10,000 shares traded.</div>
    </Card>
  );
}

const CHART_RANGES: Range[] = ["1M", "3M", "6M", "1Y", "5Y", "ALL"];
const INDEX_CODES = ["KSE100", "KSE30", "KMI30", "ALLSHR"];

export function IndexChartCard() {
  const [code, setCode] = useState("KSE100");
  const [range, setRange] = useState<Range>("1Y");
  const chart = useIndexChart(code, range);
  const indices = useIndices();
  const card = indices.data?.find((i) => i.code === code);
  return (
    <Card
      title={`${card?.name ?? code} Chart`}
      right={<Segmented options={INDEX_CODES} value={code} onChange={setCode} format={(c) => c.replace("ALLSHR", "All Share")} />}
    >
      <div style={{ marginBottom: 8 }}><Segmented options={CHART_RANGES} value={range} onChange={setRange} /></div>
      <Async query={chart} height={260}>
        {(h) => <AreaChart data={h.points.map((p) => ({ date: p.date, value: p.value }))} height={260} precision={0} />}
      </Async>
      {card && (
        <div className="grid" style={{ gridTemplateColumns: "repeat(4, 1fr)", marginTop: 10 }}>
          {[["Day High", card.high], ["Day Low", card.low], ["Prev. Close", card.prev_close], ["Close", card.value]].map(([l, v]) => (
            <div key={l as string}><div className="small muted">{l}</div><div style={{ fontWeight: 600 }}>{price(v as number | null)}</div></div>
          ))}
        </div>
      )}
      {chart.data && <div className="note">{chart.data.note}</div>}
    </Card>
  );
}

function Summary() {
  const movers = useMovers(5);
  return (
    <>
      <IndexCards />
      <div className="grid row-mo mt">
        <BreadthCard />
        <TrendCard />
        <Async query={movers} height={200}>{(m) => <MiniMovers title="Top Gainers" rows={m.gainers} />}</Async>
        <Async query={movers} height={200}>{(m) => <MiniMovers title="Top Losers" rows={m.losers} />}</Async>
      </div>
      <div className="grid row-2-equal mt">
        <MarketStateCard />
        <SectorStrip />
      </div>
      <div className="grid row-2-equal mt">
        <MoversCard />
        <IndexChartCard />
      </div>
    </>
  );
}

export function MarketOverview() {
  const params = new URLSearchParams(window.location.search);
  const [tab, setTab] = useState<Tab>((params.get("tab") as Tab) || "summary");
  return (
    <>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", gap: 12, flexWrap: "wrap" }}>
        <div>
          <h1 className="page-title">Market Overview</h1>
          <div className="page-sub">Live overview of Pakistan Stock Exchange</div>
        </div>
        <div className="pill-tabs">
          {([["summary", "Summary"], ["heatmap", "Heat Map"], ["movers", "Market Movers"]] as Array<[Tab, string]>).map(([k, l]) => (
            <button key={k} className={tab === k ? "on" : ""} onClick={() => setTab(k)}>{l}</button>
          ))}
        </div>
      </div>
      {tab === "summary" && <Summary />}
      {tab === "heatmap" && <HeatMap embedded />}
      {tab === "movers" && <MoversCard limit={25} />}
    </>
  );
}
