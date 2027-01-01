import { ArrowLeft, BadgeCheck, ExternalLink, Star } from "lucide-react";
import { Fragment, useState, type ReactNode } from "react";
import { Link, Navigate, useNavigate, useParams } from "react-router-dom";
import { useCompanyHealth, useStock, useStockProfile } from "../api/hooks";
import { HealthBadge } from "../components/HealthBadge";
import type { CompanyInfo, Signal, StockDetail, StockProfile } from "../api/types";
import { Async, Card, Change, ProbabilityGauge, SignalBadge } from "../components/ui";
import { RangeBar, StockChart } from "../components/widgets";
import { compact, pct, price, signed, trendClass } from "../lib/format";
import { useWatchlist } from "../lib/storage";

const TABS = ["Overview", "Chart", "Financials", "AI Analysis", "News", "Peers", "Company Profile"] as const;
type Tab = (typeof TABS)[number];
const HORIZON_LABEL: Record<number, string> = {
  1: "Next session (open to close)", 5: "Next 5 sessions (~1 week)", 20: "Next 20 sessions (~1 month)",
  63: "Next ~3 months", 126: "Next ~6 months", 252: "Next ~12 months",
};

const pkr = (v: number | null | undefined) => (v == null ? "–" : `PKR ${compact(v)}`);
const thousandsPkr = (v: number | null | undefined) => (v == null ? "–" : `PKR ${compact(v * 1000)}`);
const fixed = (v: number | null | undefined, d = 2) => (v == null ? "–" : v.toFixed(d));

function signalLabel(sig: Signal) {
  if (sig.signal === "BUY" && sig.rank >= 0.95) return "Strong Buy";
  if (sig.signal === "SELL" && sig.rank <= 0.05) return "Strong Sell";
  return sig.signal === "HOLD" ? "Hold" : sig.signal === "BUY" ? "Buy" : "Sell";
}

/* ---------------- header ---------------- */

function Header({ s, p }: { s: StockDetail; p?: StockProfile }) {
  const { has, toggle } = useWatchlist();
  const q = s.quote;
  return (
    <Card>
      <div className="stock-head">
        <div className="logo-badge">{s.symbol.slice(0, 4)}</div>
        <div>
          <h1 style={{ fontSize: 22, display: "flex", alignItems: "center", gap: 8 }}>
            {s.company_name}
            {s.is_active && <BadgeCheck size={18} color="var(--up)" aria-label="Listed on PSX" />}
            <button className="icon-btn" style={{ width: 30, height: 30 }} onClick={() => toggle(s.symbol)}
              title={has(s.symbol) ? "Remove from watchlist" : "Add to watchlist"}>
              <Star size={14} fill={has(s.symbol) ? "#fbbf24" : "none"} color={has(s.symbol) ? "#fbbf24" : "currentColor"} />
            </button>
          </h1>
          <div className="small muted">{s.symbol} · PSX · {s.sector}{!s.is_active && " · delisted / suspended"}</div>
          <div style={{ marginTop: 6 }}>
            <span style={{ fontSize: 26, fontWeight: 700 }}>{price(q.close)}</span> <span className="small muted">PKR</span>{" "}
            <span className={trendClass(q.change)}>{signed(q.change)} ({pct(q.change_pct)})</span>{" "}
            <span className="small muted">{q.date}</span>
          </div>
        </div>
        <div style={{ display: "grid", gap: 10 }}>
          <RangeBar label="Day Range" low={p?.day_low ?? q.low} high={p?.day_high ?? q.high} value={q.close} />
          <RangeBar label="52 Week Range" low={p?.low_52w ?? s.low_52w} high={p?.high_52w ?? s.high_52w} value={q.close} />
        </div>
        <div className="grid stock-ohlc">
          {[["Open", price(q.open)], ["High", price(q.high)], ["Low", price(q.low)], ["Volume", compact(q.volume)]].map(([l, v]) => (
            <div key={l}><div className="small muted">{l}</div><div style={{ fontWeight: 600 }}>{v}</div></div>
          ))}
        </div>
      </div>
    </Card>
  );
}

/* ---------------- AI ---------------- */

function ModelBreakdown({ sig }: { sig: Signal }) {
  if (sig.prob_lgbm == null) return null;
  const p = (v: number) => `${(v * 100).toFixed(1)}%`;
  const agree = sig.prob_dl != null && Math.abs(sig.prob_lgbm - sig.prob_dl) < 0.05;
  return (
    <div className="small" style={{ marginTop: 4 }}>
      Model A {p(sig.prob_lgbm)} · Model B {sig.prob_dl == null ? "–" : p(sig.prob_dl)}
      {sig.prob_dl != null && <div className={agree ? "up" : "muted"}>{agree ? "Both models agree" : "Models differ: weaker signal"}</div>}
    </div>
  );
}

function RiskBlock({ p }: { p: StockProfile }) {
  const r = p.risk;
  const rows: Array<[string, string]> = [];
  if (r.range_5) rows.push(["Typical 5-day range", `${price(r.range_5[0])} – ${price(r.range_5[1])}`]);
  if (r.range_20) rows.push(["Typical 20-day range", `${price(r.range_20[0])} – ${price(r.range_20[1])}`]);
  if (r.stop_2atr != null) rows.push(["Volatility stop (2×ATR)", price(r.stop_2atr)]);
  if (r.atr_14 != null) rows.push(["ATR (14)", price(r.atr_14)]);
  if (p.beta != null) rows.push(["Beta vs KSE-100", fixed(p.beta)]);
  return (
    <>
      <div className="kv small">{rows.map(([k, v]) => <Fragment key={k}><div>{k}</div><div>{v}</div></Fragment>)}</div>
      <div className="note">Ranges are ±1 standard deviation of recent daily moves (about 2 in 3 outcomes historically) and the stop is a volatility rule of thumb. They are not AI price forecasts.</div>
    </>
  );
}

function AiCard({ s, p }: { s: StockDetail; p?: StockProfile }) {
  const sig = s.signals.find((x) => x.horizon === 5) ?? s.signals[0];
  return (
    <Card title="AI Recommendation" right={<Link to="/model" className="small">How it works?</Link>}>
      {!sig ? (
        <div className="empty">No AI signal: not among today's 150 most liquid stocks.</div>
      ) : (
        <>
          <div style={{ display: "grid", gridTemplateColumns: "auto 1fr", gap: 14, alignItems: "center" }}>
            <div style={{ textAlign: "center" }}>
              <ProbabilityGauge prob={sig.prob} signal={sig.signal} />
              <div className={sig.signal === "BUY" ? "up small" : sig.signal === "SELL" ? "down small" : "muted small"}>{signalLabel(sig)}</div>
            </div>
            <div>
              <div className="small muted">{HORIZON_LABEL[sig.horizon]}</div>
              <div className="small">Top {Math.max(1, Math.round((1 - sig.rank) * 100))}% of 150 liquid stocks</div>
              <ModelBreakdown sig={sig} />
            </div>
          </div>
          <HealthRow symbol={s.symbol} />
          {p && <div className="mt"><RiskBlock p={p} /></div>}
          {p && p.reasoning.length > 0 && (
            <div className="callout mt">
              <b>✦ AI Reasoning</b>
              <ul style={{ margin: "6px 0 0", paddingLeft: 18 }}>{p.reasoning.slice(0, 4).map((r) => <li key={r}>{r}</li>)}</ul>
            </div>
          )}
          <div className="note">Next update: after today's close.</div>
        </>
      )}
    </Card>
  );
}

/** Company health next to the AI signal: two separate views, the AI does not use it. */
function HealthRow({ symbol }: { symbol: string }) {
  const h = useCompanyHealth(symbol);
  if (!h.data) return null;
  return (
    <div className="mt" style={{ display: "flex", gap: 10, alignItems: "center", flexWrap: "wrap" }}>
      <span className="small muted">Company health</span>
      <HealthBadge s={h.data.overall} symbol={symbol} year={h.data.fiscal_year} />
      <span className="small muted">FY{h.data.fiscal_year}, State Bank data vs sector peers. Not part of the AI signal.</span>
    </div>
  );
}

/* ---------------- statistics & fundamentals ---------------- */

function KeyStats({ s, p }: { s: StockDetail; p?: StockProfile }) {
  const rows: Array<[string, ReactNode]> = [
    ["P/E Ratio", p?.pe == null ? "–" : `${fixed(p.pe, 1)}${p.sector_pe ? ` (sector ${fixed(p.sector_pe, 1)})` : ""}`],
    [`EPS${p?.eps_period ? ` (FY${p.eps_period})` : ""}`, fixed(p?.eps)],
    ["Dividend Yield (12m)", p?.dividend_yield == null ? "–" : `${(p.dividend_yield * 100).toFixed(2)}%`],
    ["Market Cap", pkr(p?.market_cap)],
    ["Shares Outstanding", compact(p?.shares)],
    ["Free Float", p?.free_float_pct == null ? "–" : `${fixed(p.free_float_pct, 1)}%`],
    ["Net Profit Margin", p?.net_margin_pct == null ? "–" : `${fixed(p.net_margin_pct, 1)}%`],
    ["EPS Growth", p?.eps_growth_pct == null ? "–" : <span className={trendClass(p.eps_growth_pct)}>{fixed(p.eps_growth_pct, 1)}%</span>],
    ["Beta", fixed(p?.beta)],
    ["Avg Volume (20d)", compact(s.avg_volume_20)],
  ];
  return (
    <Card title="Key Statistics">
      <div className="kv small">{rows.map(([k, v]) => <Fragment key={k}><div>{k}</div><div>{v}</div></Fragment>)}</div>
    </Card>
  );
}

type PeriodTableData = Record<string, Record<string, number | null>>;

/** Newest period first. JSON objects with year-like keys ("2025") are re-ordered ascending by
 * JavaScript, so the order of the PSX page cannot be relied on here. */
function periodsDesc(table?: PeriodTableData): string[] {
  const key = (p: string) => {
    const m = p.match(/(?:Q(\d)\s+)?(\d{4})/);
    return m ? Number(m[2]) * 10 + (m[1] ? Number(m[1]) : 5) : 0;
  };
  return Object.keys(table ?? {}).sort((a, b) => key(b) - key(a));
}

function latestPeriod(table?: PeriodTableData) {
  const period = periodsDesc(table)[0];
  return period && table ? { period, vals: table[period] } : null;
}

/** Banks report mark-up / total income instead of sales. */
function revenue(vals: Record<string, number | null>): [string, number | null] {
  for (const k of ["Sales", "Total Income", "Mark-up Earned"]) if (vals[k] != null) return [k === "Sales" ? "Revenue" : k, vals[k]];
  return ["Revenue", null];
}

function Fundamentals({ c }: { c: CompanyInfo | null }) {
  const fy = latestPeriod(c?.financials.annual);
  const q = latestPeriod(c?.financials.quarterly);
  return (
    <Card title="Company Fundamentals">
      {!fy ? <div className="empty">No financials on the PSX company page.</div> : (
        <>
          <div className="kv small">
            <div>{revenue(fy.vals)[0]} (FY{fy.period})</div><div>{thousandsPkr(revenue(fy.vals)[1])}</div>
            <div>Net Profit (FY{fy.period})</div><div>{thousandsPkr(fy.vals["Profit after Taxation"])}</div>
            <div>EPS (FY{fy.period})</div><div>{fixed(fy.vals["EPS"])}</div>
            {q && <><div>{revenue(q.vals)[0]} ({q.period})</div><div>{thousandsPkr(revenue(q.vals)[1])}</div></>}
            {q && <><div>Net Profit ({q.period})</div><div>{thousandsPkr(q.vals["Profit after Taxation"])}</div></>}
          </div>
          <div className="note">Source: PSX company page (data by Capital Stake), fetched {c?.fetched_on}.</div>
        </>
      )}
    </Card>
  );
}

function Performance({ perf }: { perf: Record<string, number | null> }) {
  const order = ["1W", "1M", "3M", "6M", "1Y", "YTD"];
  const max = Math.max(0.01, ...order.map((k) => Math.abs(perf[k] ?? 0)));
  return (
    <Card title="Performance">
      {order.map((k) => {
        const v = perf[k];
        const w = v == null ? 0 : (Math.abs(v) / max) * 100;
        return (
          <div key={k} className="perf-row small">
            <span className="muted">{k}</span>
            <div className="perf-track"><div className="perf-fill" style={{ width: `${w}%`, background: (v ?? 0) >= 0 ? "var(--up)" : "var(--down)" }} /></div>
            <span className="num"><Change value={v} /></span>
          </div>
        );
      })}
      <div className="note">Includes dividends and bonus shares.</div>
    </Card>
  );
}

function sortedAnnouncements(c: CompanyInfo | null) {
  return [...(c?.announcements ?? [])].sort((a, b) => Date.parse(b.date) - Date.parse(a.date));
}

function Announcements({ c, limit = 5 }: { c: CompanyInfo | null; limit?: number }) {
  const items = sortedAnnouncements(c).slice(0, limit);
  return (
    <Card title="Recent Announcements" right={<span className="small muted">PSX</span>}>
      {!items.length ? <div className="empty">No announcements available.</div> : (
        <ul className="list-plain small">
          {items.map((a) => (
            <li key={a.date + a.title}>
              {a.pdf_url ? <a href={a.pdf_url} target="_blank" rel="noreferrer">{a.title} <ExternalLink size={11} /></a> : a.title}
              <div className="muted">{a.category} · {a.date}</div>
            </li>
          ))}
        </ul>
      )}
    </Card>
  );
}

/* ---------------- tabs ---------------- */

function OverviewTab({ s, p }: { s: StockDetail; p?: StockProfile }) {
  return (
    <>
      <div className="grid row-stock">
        <Card title={`${s.company_name} (${s.symbol}) · 1D · PSX`}><StockChart symbol={s.symbol} height={window.innerWidth >= 1200 ? 820 : 560} /></Card>
        <div className="grid" style={{ alignContent: "start" }}>
          <AiCard s={s} p={p} />
          <KeyStats s={s} p={p} />
        </div>
      </div>
      <div className="grid cols-3 mt">
        <Fundamentals c={p?.company ?? null} />
        {p && <Performance perf={p.performance} />}
        <Announcements c={p?.company ?? null} />
      </div>
    </>
  );
}

function PeriodTable({ title, table, money }: { title: string; table?: PeriodTableData; money: boolean }) {
  if (!table || !Object.keys(table).length) return null;
  const periods = periodsDesc(table);
  const metrics = Object.keys(table[periods[0]]);
  return (
    <Card title={title}>
      <table>
        <thead><tr><th>Metric</th>{periods.map((p) => <th key={p} className="num">{p}</th>)}</tr></thead>
        <tbody>
          {metrics.map((m) => (
            <tr key={m}>
              <td>{m}</td>
              {periods.map((p) => {
                const v = table[p][m];
                return <td key={p} className="num">{money && m !== "EPS" ? thousandsPkr(v) : fixed(v)}</td>;
              })}
            </tr>
          ))}
        </tbody>
      </table>
    </Card>
  );
}

function FinancialsTab({ c }: { c: CompanyInfo | null }) {
  if (!c) return <div className="empty">No PSX company page data for this symbol.</div>;
  return (
    <div className="grid">
      <PeriodTable title="Annual" table={c.financials.annual} money />
      <PeriodTable title="Quarterly" table={c.financials.quarterly} money />
      <PeriodTable title="Ratios" table={c.ratios} money={false} />
      <div className="note">Source: PSX company page (data by Capital Stake; may be standardised). Check the company's own reports for official figures.</div>
    </div>
  );
}

function AiTab({ s, p }: { s: StockDetail; p?: StockProfile }) {
  if (!s.signals.length) return <div className="empty">No AI signal: not among today's 150 most liquid stocks.</div>;
  return (
    <div className="grid row-2-equal">
      <Card title="AI signals">
        <div className="grid cols-2">
          {s.signals.map((sig) => (
            <div key={sig.horizon} style={{ textAlign: "center" }}>
              <ProbabilityGauge prob={sig.prob} signal={sig.signal} />
              <div className="small">{HORIZON_LABEL[sig.horizon]}</div>
              <div className="small muted">Top {Math.max(1, Math.round((1 - sig.rank) * 100))}% · {signalLabel(sig)}</div>
              <ModelBreakdown sig={sig} />
            </div>
          ))}
        </div>
        <div className="note">
          Probability that the stock beats the median of the 150 most liquid PSX stocks: the average of the two
          models inside Nova AI (historical AUC ≈ 0.56 for 5 sessions, 0.58 for 20).
        </div>
      </Card>
      <Card title="Why this signal">
        {p ? <ul style={{ margin: 0, paddingLeft: 18 }}>{p.reasoning.map((r) => <li key={r} style={{ marginBottom: 6 }}>{r}</li>)}</ul> : null}
        {p && <div className="mt"><RiskBlock p={p} /></div>}
        <div className="note"><Link to="/model">See how the models performed out-of-sample →</Link></div>
      </Card>
    </div>
  );
}

function NewsTab({ c }: { c: CompanyInfo | null }) {
  const [cat, setCat] = useState("All");
  const all = sortedAnnouncements(c);
  const cats = ["All", ...new Set(all.map((a) => a.category))];
  const items = all.filter((a) => cat === "All" || a.category === cat);
  return (
    <Card title="PSX Announcements" right={
      <select value={cat} onChange={(e) => setCat(e.target.value)}>{cats.map((x) => <option key={x}>{x}</option>)}</select>
    }>
      {!items.length ? <div className="empty">No announcements.</div> : (
        <table>
          <thead><tr><th>Date</th><th>Category</th><th>Title</th><th /></tr></thead>
          <tbody>
            {items.map((a) => (
              <tr key={a.date + a.title}>
                <td className="muted small" style={{ whiteSpace: "nowrap" }}>{a.date}</td>
                <td className="small">{a.category}</td>
                <td>{a.title}</td>
                <td>{a.pdf_url && <a href={a.pdf_url} target="_blank" rel="noreferrer">PDF <ExternalLink size={11} /></a>}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
      <div className="note">Company news from Business Recorder / Dawn arrives with Phase 5 (NLP).</div>
    </Card>
  );
}

function PeersTab({ p }: { p?: StockProfile }) {
  const navigate = useNavigate();
  if (!p?.peers.length) return <div className="empty">No peers found.</div>;
  return (
    <Card title="Peers (same sector, most traded)">
      <table>
        <thead>
          <tr><th>Symbol</th><th>Company</th><th className="num">Price</th><th className="num">1D</th><th className="num">1M</th>
            <th className="num">1Y</th><th className="num">P/E</th><th className="num">Market Cap</th><th className="num">AI 5d</th></tr>
        </thead>
        <tbody>
          {p.peers.map((r) => (
            <tr key={r.symbol} className="clickable" onClick={() => navigate(`/stocks/${r.symbol}`)}
              style={r.is_self ? { background: "var(--panel-2)" } : undefined}>
              <td><b>{r.symbol}</b></td>
              <td>{r.company_name}</td>
              <td className="num">{price(r.close)}</td>
              <td className="num"><Change value={r.change_pct} /></td>
              <td className="num"><Change value={r.ret_1m} digits={1} /></td>
              <td className="num"><Change value={r.ret_1y} digits={1} /></td>
              <td className="num">{fixed(r.pe, 1)}</td>
              <td className="num">{pkr(r.market_cap)}</td>
              <td className="num">{r.signal_5 ? <SignalBadge signal={r.signal_5} /> : "–"}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </Card>
  );
}

function ProfileTab({ p }: { p?: StockProfile }) {
  const c = p?.company;
  if (!c) return <div className="empty">No PSX company page data for this symbol.</div>;
  const pr = c.profile;
  return (
    <div className="grid row-2-equal">
      <Card title="Business">
        <p style={{ marginTop: 0 }}>{pr.description ?? "No description on the PSX page."}</p>
        <div className="kv small">
          <div>Website</div><div>{pr.website ? <a href={`https://${pr.website.replace(/^https?:\/\//, "")}`} target="_blank" rel="noreferrer">{pr.website}</a> : "–"}</div>
          <div>Fiscal year end</div><div>{pr.fiscal_year_end ?? "–"}</div>
          <div>Auditor</div><div>{pr.auditor ?? "–"}</div>
          <div>Registrar</div><div>{pr.registrar ?? "–"}</div>
          <div>Address</div><div>{pr.address ?? "–"}</div>
        </div>
      </Card>
      <div className="grid" style={{ alignContent: "start" }}>
        <Card title="Key People">
          <ul className="list-plain small">{pr.key_people.map((k) => <li key={k.name + k.role}><b>{k.name}</b> <span className="muted">· {k.role}</span></li>)}</ul>
        </Card>
        <Card title="Dividends, bonus & corporate actions">
          {!p.corporate_actions.length ? <div className="empty">None since 2014.</div> : (
            <ul className="list-plain small">{p.corporate_actions.map((a) => <li key={a.date}>{a.date}: {a.description}</li>)}</ul>
          )}
          <div className="note">Estimated from PSX's price adjustment on each ex-date.</div>
        </Card>
      </div>
      <div className="note">Source: <a href={c.source_url} target="_blank" rel="noreferrer">PSX company page</a>, fetched {c.fetched_on}.</div>
    </div>
  );
}

export function StockDetails() {
  const { symbol } = useParams();
  const sym = symbol?.toUpperCase();
  const [tab, setTab] = useState<Tab>("Overview");
  const stock = useStock(sym);
  const profile = useStockProfile(sym);
  const { symbols } = useWatchlist();

  if (!sym) return <Navigate to={`/stocks/${symbols[0] ?? "OGDC"}`} replace />;

  return (
    <>
      <Link to="/" className="small" style={{ display: "inline-flex", alignItems: "center", gap: 4, marginBottom: 10 }}>
        <ArrowLeft size={14} /> Back to Dashboard
      </Link>
      <Async query={stock} height={400}>
        {(s) => {
          const p = profile.data;
          return (
            <>
              <Header s={s} p={p} />
              <div className="tabs-line">
                {TABS.map((t) => <button key={t} className={tab === t ? "on" : ""} onClick={() => setTab(t)}>{t}</button>)}
              </div>
              {tab === "Overview" && <OverviewTab s={s} p={p} />}
              {tab === "Chart" && <Card title={`${s.company_name} (${s.symbol})`}><StockChart symbol={s.symbol} height={680} /></Card>}
              {tab === "Financials" && <FinancialsTab c={p?.company ?? null} />}
              {tab === "AI Analysis" && <AiTab s={s} p={p} />}
              {tab === "News" && <NewsTab c={p?.company ?? null} />}
              {tab === "Peers" && <PeersTab p={p} />}
              {tab === "Company Profile" && <ProfileTab p={p} />}
            </>
          );
        }}
      </Async>
    </>
  );
}
