import type { ReactNode } from "react";
import type { Range, SignalLabel } from "../api/types";
import { pct, trendClass } from "../lib/format";

export function Card({ title, right, children, className = "" }: {
  title?: ReactNode; right?: ReactNode; children: ReactNode; className?: string;
}) {
  return (
    <section className={`card ${className}`}>
      {(title || right) && (
        <div className="card-head">
          {title && <h3>{title}</h3>}
          {right && <div className="right">{right}</div>}
        </div>
      )}
      {children}
    </section>
  );
}

export function Change({ value, digits = 2 }: { value: number | null | undefined; digits?: number }) {
  return <span className={trendClass(value)}>{pct(value, digits)}</span>;
}

export function SignalBadge({ signal }: { signal: SignalLabel }) {
  return <span className={`badge ${signal}`}>{signal}</span>;
}

export function Loading({ height = 80 }: { height?: number }) {
  return <div className="skeleton" style={{ height }} />;
}

export function ErrorBox({ error }: { error: unknown }) {
  const msg = error instanceof Error ? error.message : "Something went wrong";
  return (
    <div className="error-box">
      {msg}
      <div className="small muted">Is the API running? Start it with <code>psx-api</code>.</div>
    </div>
  );
}

/** Renders loading / error states, then children once data is ready. */
export function Async<T>({ query, height, children }: {
  query: { data?: T; isLoading: boolean; error: unknown };
  height?: number;
  children: (data: T) => ReactNode;
}) {
  if (query.isLoading) return <Loading height={height} />;
  if (query.error) return <ErrorBox error={query.error} />;
  if (query.data === undefined) return null;
  return <>{children(query.data)}</>;
}

export const RANGES: Range[] = ["1M", "3M", "6M", "1Y", "5Y", "ALL"];

export function Segmented<T extends string | number>({ options, value, onChange, format }: {
  options: T[]; value: T; onChange: (v: T) => void; format?: (v: T) => string;
}) {
  return (
    <div className="seg">
      {options.map((o) => (
        <button key={String(o)} className={o === value ? "on" : ""} onClick={() => onChange(o)}>
          {format ? format(o) : String(o)}
        </button>
      ))}
    </div>
  );
}

/** Semi-circle gauge for a 0-1 probability. */
export function ProbabilityGauge({ prob, signal }: { prob: number; signal: SignalLabel }) {
  const r = 52, c = Math.PI * r;
  const color = signal === "BUY" ? "var(--up)" : signal === "SELL" ? "var(--down)" : "var(--muted)";
  return (
    <div className="gauge-wrap">
      <svg width="140" height="74" viewBox="0 0 140 74">
        <path d="M18 66 A52 52 0 0 1 122 66" fill="none" stroke="var(--border)" strokeWidth="11" strokeLinecap="round" />
        <path
          d="M18 66 A52 52 0 0 1 122 66" fill="none" stroke={color} strokeWidth="11" strokeLinecap="round"
          strokeDasharray={`${c * prob} ${c}`}
        />
        <text x="70" y="60" textAnchor="middle" fill={color} fontSize="22" fontWeight="700">{signal}</text>
      </svg>
      <div style={{ fontWeight: 600 }}>{(prob * 100).toFixed(1)}%</div>
      <div className="small muted">outperform probability</div>
    </div>
  );
}
