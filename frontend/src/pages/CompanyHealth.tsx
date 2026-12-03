import { AlertTriangle } from "lucide-react";
import { useState } from "react";
import { CartesianGrid, Legend, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { ApiError, useCompanyHealth } from "../api/hooks";
import type { CompanyHealth as Health, HealthMeasure, HealthStatus } from "../api/types";
import { Card, ErrorBox, Loading } from "../components/ui";
import { date } from "../lib/format";

const axis = { fill: "var(--muted)", fontSize: 11 };
const tooltipStyle = { contentStyle: { background: "var(--panel)", border: "1px solid var(--border)", borderRadius: 8 } };

/** Plain-language meaning of each area, shown under its rating. */
const GROUP_HELP: Record<string, string> = {
  Profitability: "How much profit the company earns from its sales and from its owners' money.",
  Debt: "How much the company owes, and how easily its profits cover the interest.",
  Liquidity: "Whether short-term assets cover the bills due within a year.",
  "Cash flow": "Whether the business brings in real cash, not only accounting profit.",
  Growth: "How sales and profit changed from the year before.",
  Dividends: "How much of the profit is paid out to shareholders in cash.",
  "Asset quality": "How many loans have gone bad, and how much has been set aside for them.",
  Capital: "Owners' money as a cushion against losses.",
  Lending: "How much of the deposits the bank lends out. Shown for information; neither high nor low is better.",
};

const MULTIPLES = new Set(["interest_cover", "current_ratio"]);
const fmt = (key: string, v: number | null | undefined) =>
  v == null ? "–" : MULTIPLES.has(key) ? `${v.toFixed(2)}x` : `${(v * 100).toFixed(1)}%`;

function StatusBadge({ s }: { s: HealthStatus }) {
  if (!s) return <span className="tone-badge" style={{ color: "var(--muted)", borderColor: "var(--border)" }}>Not rated</span>;
  const tone = s === "Strong" ? "up" : s === "Weak" ? "down" : "warn";
  return <span className={`tone-badge ${tone}`}>{s}</span>;
}

function Summary({ h }: { h: Health }) {
  const rated = h.groups.filter((g) => g.status);
  const strong = rated.filter((g) => g.status === "Strong").length;
  const weak = rated.filter((g) => g.status === "Weak").length;
  const peers = h.measures.some((m) => m.peers === "sector") ? `other companies in the ${h.sector} sector` : "all listed companies";
  return (
    <Card title="Company Health" right={<span className="small muted">FY{h.fiscal_year} · year ended {date(h.period_end)}</span>}>
      <div style={{ fontSize: 15, marginBottom: 14 }}>
        <b>{strong}</b> of {rated.length} areas strong{weak ? <>, <b>{weak}</b> weak</> : ""}, compared with {peers} in the same year.
      </div>
      <div className="grid" style={{ gridTemplateColumns: "repeat(auto-fit, minmax(210px, 1fr))" }}>
        {h.groups.map((g) => (
          <div key={g.group} className="card" style={{ padding: 12 }}>
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 8 }}>
              <b>{g.group}</b>
              <StatusBadge s={g.status} />
            </div>
            <div className="small muted" style={{ marginTop: 6 }}>{GROUP_HELP[g.group] ?? ""}</div>
          </div>
        ))}
      </div>
    </Card>
  );
}

function MeasuresTable({ h }: { h: Health }) {
  const groups = [...new Set(h.measures.map((m) => m.group))];
  return (
    <Card title="Measures" right={<span className="small muted">vs {h.measures[0]?.peers === "sector" ? "sector" : "all-company"} median</span>}>
      <div style={{ overflowX: "auto" }}>
        <table>
          <thead>
            <tr><th>Measure</th><th className="num">{h.symbol}</th><th className="num">Peer median</th><th>Better when</th><th>Status</th></tr>
          </thead>
          <tbody>
            {groups.map((g) => h.measures.filter((m) => m.group === g).map((m, i) => (
              <tr key={m.key}>
                <td>
                  {i === 0 && <div className="small muted" style={{ textTransform: "uppercase", letterSpacing: 0.4 }}>{g}</div>}
                  {m.label}
                  {m.flag === "basis_change" && (
                    <div className="small" style={{ color: "var(--warn)", display: "flex", gap: 4, alignItems: "center" }}>
                      <AlertTriangle size={12} /> Sales and assets both changed a lot: possibly a change in reporting, not real growth.
                    </div>
                  )}
                  {m.note && <div className="small muted">{m.note}</div>}
                </td>
                <td className="num"><b>{fmt(m.key, m.value)}</b></td>
                <td className="num muted">{fmt(m.key, m.peer_median)}</td>
                <td className="muted small">{m.better === "higher" ? "Higher" : m.better === "lower" ? "Lower" : "–"}</td>
                <td><StatusBadge s={m.status} /></td>
              </tr>
            )))}
          </tbody>
        </table>
      </div>
    </Card>
  );
}

function TrendChart({ h }: { h: Health }) {
  const options = h.measures.map((m) => m.key);
  const [key, setKey] = useState<string>(options[0]);
  const m = h.measures.find((x) => x.key === key) as HealthMeasure;
  const scale = MULTIPLES.has(key) ? 1 : 100;
  const rows = h.history.map((r) => ({
    year: `FY${r.year}`,
    [h.symbol]: r[key] == null ? null : (r[key] as number) * scale,
    "Peer median": r[`${key}_median`] == null ? null : (r[`${key}_median`] as number) * scale,
  }));
  const unit = MULTIPLES.has(key) ? "x" : "%";
  return (
    <Card title="Trend over the years" className="mt" right={
      <select className="input" value={key} onChange={(e) => setKey(e.target.value)} style={{ maxWidth: 260 }}>
        {h.measures.map((x) => <option key={x.key} value={x.key}>{x.label}</option>)}
      </select>
    }>
      <ResponsiveContainer width="100%" height={260}>
        <LineChart data={rows} margin={{ top: 10, right: 16, left: 0, bottom: 0 }}>
          <CartesianGrid stroke="var(--border)" vertical={false} />
          <XAxis dataKey="year" tick={axis} />
          <YAxis tick={axis} width={56} tickFormatter={(v: number) => `${v.toFixed(unit === "x" ? 1 : 0)}${unit}`} />
          <Tooltip {...tooltipStyle} formatter={(v) => (v == null ? "–" : `${Number(v).toFixed(unit === "x" ? 2 : 1)}${unit}`)} />
          <Legend />
          <Line isAnimationActive={false} type="monotone" dataKey={h.symbol} stroke="var(--brand)" strokeWidth={2.5} dot={{ r: 3 }} connectNulls />
          <Line isAnimationActive={false} type="monotone" dataKey="Peer median" stroke="var(--muted)" strokeDasharray="5 4" dot={false} connectNulls />
        </LineChart>
      </ResponsiveContainer>
      <div className="note">{m.label}. {m.better === "higher" ? "Higher is better." : m.better === "lower" ? "Lower is better." : ""}</div>
    </Card>
  );
}

export function CompanyHealthTab({ symbol }: { symbol: string }) {
  const q = useCompanyHealth(symbol);
  if (q.isLoading) return <Loading height={400} />;
  if (q.error instanceof ApiError && q.error.status === 404) {
    return (
      <Card title="Company Health">
        <div className="empty">
          State Bank financial data is not available for {symbol}. It covers non-financial companies and banks
          listed at PSX; insurance, modarabas, funds and newly listed companies are not included.
        </div>
      </Card>
    );
  }
  if (q.error) return <ErrorBox error={q.error} onRetry={q.refetch} />;
  const h = q.data!;
  return (
    <div className="grid">
      <Summary h={h} />
      <div>
        <MeasuresTable h={h} />
        <TrendChart h={h} />
      </div>
      <div className="note">
        Source: {h.source}, FY{h.years_available[0]}–FY{h.years_available[h.years_available.length - 1]}. Each measure is
        ranked against the same sector in the same year: top third Strong, bottom third Weak.{" "}
        {h.kind === "bank"
          ? "A loss counts as Weak whatever the rank."
          : "A loss, negative operating cash flow, liabilities above assets or a very low interest cover or current ratio count as Weak whatever the rank. State Bank figures can be for the whole group in some years and the company alone in others."}{" "}
        This describes the company's financial condition; it is not a prediction of the share price.
      </div>
    </div>
  );
}

