import { type ReactNode, useEffect } from "react";
import { ApiError } from "../api/hooks";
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

/** What to tell the user about a failed request; technical details only go to the console. */
function friendlyError(error: unknown): { title: string; hint: string; canRetry: boolean } {
  if (error instanceof ApiError && error.status === 404) {
    const symbol = error.message.match(/^Unknown symbol (.+)$/)?.[1];
    if (symbol) return { title: `We couldn't find the stock ${symbol}.`, hint: "Please check the symbol and try again.", canRetry: false };
    if (error.message.startsWith("No model for horizon")) {
      return { title: "This forecast isn't available yet.", hint: "Please choose another time period.", canRetry: false };
    }
    if (error.message.startsWith("Unknown index")) {
      return { title: "This index isn't available.", hint: "Please choose another index.", canRetry: false };
    }
  }
  return { title: "This section couldn't be loaded.", hint: "Please try again in a moment.", canRetry: true };
}

export function ErrorBox({ error, onRetry }: { error: unknown; onRetry?: () => unknown }) {
  useEffect(() => console.error("StockNova request failed:", error), [error]);
  const { title, hint, canRetry } = friendlyError(error);
  return (
    <div className="error-box">
      {title}
      <div className="small muted">{hint}</div>
      {canRetry && onRetry && <button className="btn-outline small-btn" style={{ marginTop: 10 }} onClick={() => onRetry()}>Try again</button>}
    </div>
  );
}

/** Renders loading / error states, then children once data is ready. */
export function Async<T>({ query, height, children }: {
  query: { data?: T; isLoading: boolean; error: unknown; refetch?: () => unknown };
  height?: number;
  children: (data: T) => ReactNode;
}) {
  if (query.isLoading) return <Loading height={height} />;
  if (query.error) return <ErrorBox error={query.error} onRetry={query.refetch} />;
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
