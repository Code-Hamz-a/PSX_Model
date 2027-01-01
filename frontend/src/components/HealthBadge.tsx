import { Link } from "react-router-dom";

/** Company health (State Bank data, ranked against sector peers). Not a prediction. */
export function HealthBadge({ s, symbol, year }: { s: string | null | undefined; symbol?: string; year?: number | null }) {
  const tone = s === "Strong" ? "up" : s === "Weak" ? "down" : s === "Average" ? "warn" : "";
  const badge = s ? (
    <span className={`tone-badge ${tone}`} title={year ? `Company health, FY${year} (State Bank data)` : "Company health"}>{s}</span>
  ) : (
    <span className="tone-badge" style={{ color: "var(--muted)", borderColor: "var(--border)" }}>Not rated</span>
  );
  if (!symbol || !s) return badge;
  return <Link to={`/fundamentals/${symbol}?tab=${encodeURIComponent("Company Health")}`}>{badge}</Link>;
}
