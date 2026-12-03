import { ArrowDown, ArrowLeft, ArrowUp, ExternalLink, Star } from "lucide-react";
import { useState } from "react";
import { Link, Navigate, useNavigate, useParams, useSearchParams } from "react-router-dom";
import {
  Bar, BarChart, CartesianGrid, Cell, Legend, ResponsiveContainer, Tooltip, XAxis, YAxis,
} from "recharts";
import { useFundamentals, useStock } from "../api/hooks";
import type { FinancialPoint, Fundamentals as F, RatioCard } from "../api/types";
import { SymbolPicker } from "../components/SymbolPicker";
import { Async, Card, Change, Segmented } from "../components/ui";
import { compact, date, pct, price, trendClass } from "../lib/format";
import { useWatchlist } from "../lib/storage";
import { CompanyHealthTab } from "./CompanyHealth";

const TABS = ["Overview", "Company Health", "Financials", "Ratios", "Performance", "Shareholding", "News"] as const;
type Tab = (typeof TABS)[number];

const axis = { fill: "var(--muted)", fontSize: 11 };
const tooltipStyle = { contentStyle: { background: "var(--panel)", border: "1px solid var(--border)", borderRadius: 8 } };
const fmtUnit = (v: number | null, unit: string) =>
  v == null ? "–" : unit === "%" ? `${v.toFixed(2)}%` : unit === "x" ? v.toFixed(2) : price(v);
const thousands = (v: number | null) => (v == null ? "–" : `PKR ${compact(v * 1000)}`);

const TAG_TONE: Record<string, string> = {
  "Below sector": "up", Attractive: "up", "Above avg": "up", Strong: "up", High: "up",
  "Above sector": "warn", Fair: "warn", Expensive: "down", "Below avg": "down", Weak: "down", Low: "down",
};

/* ---------------- header ---------------- */

function Header({ f }: { f: F }) {
  const { has, toggle } = useWatchlist();
  const navigate = useNavigate();
  const stock = useStock(f.symbol);
  const q = stock.data?.quote;
  return (
    <Card>
      <div style={{ display: "flex", alignItems: "center", gap: 18, flexWrap: "wrap" }}>
        <div className="logo-badge">{f.symbol.slice(0, 4)}</div>
        <div style={{ flex: 1, minWidth: 220 }}>
          <h1 style={{ fontSize: 22 }}>{f.symbol}</h1>
          <div>{f.company_name}</div>
          <div className="small muted">{f.sector}</div>
        </div>
        <div>
          <div className="small muted">PKR</div>
          <div style={{ fontSize: 26, fontWeight: 700 }}>{price(f.close)}</div>
          {q && <div className={`small ${trendClass(q.change)}`}><Change value={q.change_pct} /></div>}
          <div className="small muted">Last update: {date(f.as_of)} close</div>
        </div>
        <div style={{ display: "flex", gap: 8 }}>
          <button className="input" onClick={() => toggle(f.symbol)}>
            <Star size={13} fill={has(f.symbol) ? "#fbbf24" : "none"} color={has(f.symbol) ? "#fbbf24" : "currentColor"} />{" "}
            {has(f.symbol) ? "In Watchlist" : "Add To Watchlist"}
          </button>
          <button className="input" style={{ background: "var(--brand)", color: "white", border: 0 }} onClick={() => navigate("/portfolio")}>Trade</button>
        </div>
      </div>
    </Card>
  );
}

/* ---------------- overview ---------------- */

function RatioTile({ r }: { r: RatioCard }) {
  const tone = r.tag ? TAG_TONE[r.tag] ?? "muted" : "muted";
  return (
    <div className="card" style={{ padding: 12 }}>
      <div className="small muted">{r.label}</div>
      <div style={{ fontSize: 18, fontWeight: 700 }}>{fmtUnit(r.value, r.unit)}</div>
      <div className="small muted">Sector median: {fmtUnit(r.sector_median, r.unit)}</div>
      {r.tag && <span className={`label-pill ${tone === "up" ? "buy" : tone === "down" ? "sell" : "hold"}`} style={{ marginTop: 6, minWidth: 0 }}>{r.tag}</span>}
    </div>
  );
}

function Highlights({ f }: { f: F }) {
  return (
    <div className="grid" style={{ gridTemplateColumns: "repeat(auto-fit, minmax(150px, 1fr))" }}>
      {f.highlights.map((h) => (
        <div key={h.label} className="card" style={{ padding: 12, textAlign: "center" }}>
          <div className="small muted">{h.label}</div>
          <div style={{ fontSize: 17, fontWeight: 700, margin: "4px 0" }}>
            {h.unit === "pkr_thousands" ? thousands(h.value) : h.unit === "x" ? (h.value == null ? "–" : h.value.toFixed(2)) :
              h.label === "Market Cap" ? (h.value == null ? "–" : `PKR ${compact(h.value)}`) : price(h.value)}
          </div>
          <div className="small">
            {h.yoy != null ? (
              <span className={trendClass(h.yoy)}>{h.yoy >= 0 ? <ArrowUp size={11} /> : <ArrowDown size={11} />} {pct(h.yoy, 1)} YoY</span>
            ) : <span className="muted">{h.period ?? ""}</span>}
          </div>
        </div>
      ))}
    </div>
  );
}

type Metric = "revenue" | "net_profit" | "eps";

function FinancialChart({ data }: { data: FinancialPoint[] }) {
  const [metric, setMetric] = useState<Metric>("revenue");
  const label = { revenue: data[0]?.revenue_label ?? "Revenue", net_profit: "Net Profit", eps: "EPS" };
  // Money in PKR billions (source figures are in thousands); EPS in rupees.
  const rows = data.map((d) => ({
    period: d.period,
    value: d[metric] == null ? null : metric === "eps" ? d[metric] : (d[metric] as number) / 1e6,
  }));
  return (
    <Card title="Financial Performance" right={<Segmented options={["revenue", "net_profit", "eps"] as Metric[]} value={metric} onChange={setMetric} format={(m) => label[m]} />}>
      {!data.length ? <div className="empty">No financials on the PSX company page.</div> : (
        <ResponsiveContainer width="100%" height={260}>
          <BarChart data={rows} margin={{ top: 10, right: 10, left: 0, bottom: 0 }}>
            <CartesianGrid stroke="var(--border)" vertical={false} />
            <XAxis dataKey="period" tick={axis} />
            <YAxis tick={axis} width={60} tickFormatter={(v: number) => (metric === "eps" ? v.toFixed(0) : `${v.toFixed(0)}B`)} />
            <Tooltip {...tooltipStyle} formatter={(v) => (metric === "eps" ? `Rs ${Number(v).toFixed(2)}` : `PKR ${Number(v).toFixed(2)}B`)} />
            <Bar isAnimationActive={false} dataKey="value" name={label[metric]} radius={[4, 4, 0, 0]} maxBarSize={90}>
              {rows.map((r) => <Cell key={r.period} fill={(r.value ?? 0) >= 0 ? (metric === "revenue" ? "var(--up)" : "var(--accent)") : "var(--down)"} />)}
            </Bar>
          </BarChart>
        </ResponsiveContainer>
      )}
      <div className="note">Fiscal years as reported on the PSX company page (data by Capital Stake).</div>
    </Card>
  );
}

function OverviewTab({ f }: { f: F }) {
  return (
    <div className="grid">
      <Card title="Key Ratios Comparison" right={<span className="small muted">vs median of {f.sector_size} {f.sector} companies</span>}>
        <div className="grid" style={{ gridTemplateColumns: "repeat(auto-fit, minmax(160px, 1fr))" }}>
          {f.ratios.filter((r) => r.value != null || r.sector_median != null).map((r) => <RatioTile key={r.key} r={r} />)}
        </div>
        <div className="note">P/B, ROE and ROA need balance-sheet data that the PSX company page does not provide; see the Company Health tab for ROE, debt, liquidity and cash flow from State Bank data.</div>
      </Card>
      <Card title={`Key Financial Highlights${f.annual.length ? ` (FY${f.annual[f.annual.length - 1].period})` : ""}`}><Highlights f={f} /></Card>
      <FinancialChart data={f.annual} />
    </div>
  );
}

/* ---------------- other tabs ---------------- */

function SeriesTable({ title, data }: { title: string; data: FinancialPoint[] }) {
  if (!data.length) return null;
  const rows: Array<[string, (d: FinancialPoint) => string]> = [
    [data[0].revenue_label, (d) => thousands(d.revenue)],
    ["Net Profit", (d) => thousands(d.net_profit)],
    ["EPS (Rs)", (d) => (d.eps == null ? "–" : d.eps.toFixed(2))],
  ];
  const cols = [...data].reverse();
  return (
    <Card title={title}>
      <table>
        <thead><tr><th>Metric</th>{cols.map((d) => <th key={d.period} className="num">{d.period}</th>)}</tr></thead>
        <tbody>{rows.map(([label, fn]) => <tr key={label}><td>{label}</td>{cols.map((d) => <td key={d.period} className="num">{fn(d)}</td>)}</tr>)}</tbody>
      </table>
    </Card>
  );
}

function RatiosTab({ f }: { f: F }) {
  const hist = [...f.ratio_history].reverse();
  const metrics = hist.length ? Object.keys(hist[0]).filter((k) => k !== "period") : [];
  return (
    <div className="grid">
      <Card title="Current vs sector">
        <div className="grid" style={{ gridTemplateColumns: "repeat(auto-fit, minmax(160px, 1fr))" }}>
          {f.ratios.filter((r) => r.value != null || r.sector_median != null).map((r) => <RatioTile key={r.key} r={r} />)}
        </div>
      </Card>
      {hist.length > 0 && (
        <Card title="Ratio history">
          <table>
            <thead><tr><th>Ratio</th>{hist.map((h) => <th key={String(h.period)} className="num">{h.period}</th>)}</tr></thead>
            <tbody>
              {metrics.map((m) => (
                <tr key={m}><td>{m}</td>{hist.map((h) => <td key={String(h.period)} className="num">{typeof h[m] === "number" ? (h[m] as number).toFixed(2) : "–"}</td>)}</tr>
              ))}
            </tbody>
          </table>
        </Card>
      )}
    </div>
  );
}

function PerformanceTab({ f }: { f: F }) {
  const rows = f.performance.map((p) => ({
    period: p.period,
    [f.symbol]: p.stock == null ? null : p.stock * 100,
    Sector: p.sector == null ? null : p.sector * 100,
    "KSE-100": p.kse100 == null ? null : p.kse100 * 100,
  }));
  return (
    <div className="grid">
      <Card title={`${f.symbol} vs sector median vs KSE-100`}>
        <ResponsiveContainer width="100%" height={300}>
          <BarChart data={rows} margin={{ top: 10, right: 10, left: 0, bottom: 0 }}>
            <CartesianGrid stroke="var(--border)" vertical={false} />
            <XAxis dataKey="period" tick={axis} />
            <YAxis tick={axis} tickFormatter={(v: number) => `${v.toFixed(0)}%`} />
            <Tooltip {...tooltipStyle} formatter={(v) => `${Number(v).toFixed(2)}%`} />
            <Legend />
            <Bar isAnimationActive={false} dataKey={f.symbol} fill="var(--accent)" radius={[3, 3, 0, 0]} />
            <Bar isAnimationActive={false} dataKey="Sector" fill="var(--warn)" radius={[3, 3, 0, 0]} />
            <Bar isAnimationActive={false} dataKey="KSE-100" fill="#94a3b8" radius={[3, 3, 0, 0]} />
          </BarChart>
        </ResponsiveContainer>
        <div className="note">Stock and sector returns include dividends; KSE-100 is a price index (reconstructed before Oct 2026, see Market Overview).</div>
      </Card>
    </div>
  );
}

function ShareholdingTab({ f }: { f: F }) {
  const e = f.equity;
  return (
    <Card title="Equity profile">
      <div className="kv">
        <div>Shares outstanding</div><div>{compact(e.shares ?? null)}</div>
        <div>Free float (shares)</div><div>{compact(e.free_float_shares ?? null)}</div>
        <div>Free float</div><div>{e.free_float_pct == null ? "–" : `${e.free_float_pct.toFixed(2)}%`}</div>
        <div>Market cap</div><div>{e.market_cap == null ? "–" : `PKR ${compact(e.market_cap)}`}</div>
      </div>
      <div className="note">The detailed shareholding pattern (directors, institutions, public) is published in each company's annual report; it is not on the PSX company page yet.</div>
    </Card>
  );
}

function NewsTab({ f }: { f: F }) {
  const items = [...f.announcements].sort((a, b) => Date.parse(b.date) - Date.parse(a.date));
  return (
    <Card title="PSX Announcements">
      {!items.length ? <div className="empty">No announcements.</div> : (
        <ul className="list-plain">
          {items.map((a) => (
            <li key={a.date + a.title}>
              {a.pdf_url ? <a href={a.pdf_url} target="_blank" rel="noreferrer">{a.title} <ExternalLink size={11} /></a> : a.title}
              <div className="small muted">{a.category} · {a.date}</div>
            </li>
          ))}
        </ul>
      )}
    </Card>
  );
}

export function FundamentalAnalysis({ initialTab = "Overview", base = "/fundamentals" }: { initialTab?: Tab; base?: string }) {
  const { symbol } = useParams();
  const sym = symbol?.toUpperCase();
  // ?tab=Company%20Health opens a tab directly (links from other pages and the chatbot).
  const [params] = useSearchParams();
  const requested = params.get("tab");
  const [tab, setTab] = useState<Tab>(TABS.find((t) => t === requested) ?? initialTab);
  const data = useFundamentals(sym);
  const navigate = useNavigate();
  const { symbols } = useWatchlist();
  if (!sym) return <Navigate to={`${base}/${symbols[0] ?? "HBL"}`} replace />;

  return (
    <>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 10, gap: 10 }}>
        <Link to="/" className="small" style={{ display: "inline-flex", alignItems: "center", gap: 4 }}><ArrowLeft size={14} /> Back to Dashboard</Link>
        <SymbolPicker onSelect={(s) => navigate(`${base}/${s}`)} />
      </div>
      <Async query={data} height={500}>
        {(f) => (
          <>
            <Header f={f} />
            <div className="tabs-line">
              {TABS.map((t) => <button key={t} className={tab === t ? "on" : ""} onClick={() => setTab(t)}>{t}</button>)}
            </div>
            {tab === "Overview" && <OverviewTab f={f} />}
            {tab === "Company Health" && <CompanyHealthTab symbol={f.symbol} />}
            {tab === "Financials" && (
              <div className="grid">
                <SeriesTable title="Annual" data={f.annual} />
                <SeriesTable title="Quarterly" data={f.quarterly} />
                <div className="note">Source: PSX company page (data by Capital Stake), fetched {f.profile_fetched_on ?? "–"}. Check the company's own reports for official figures.</div>
              </div>
            )}
            {tab === "Ratios" && <RatiosTab f={f} />}
            {tab === "Performance" && <PerformanceTab f={f} />}
            {tab === "Shareholding" && <ShareholdingTab f={f} />}
            {tab === "News" && <NewsTab f={f} />}
          </>
        )}
      </Async>
    </>
  );
}
