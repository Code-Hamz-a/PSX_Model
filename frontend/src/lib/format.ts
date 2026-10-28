const nf2 = new Intl.NumberFormat("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 });

export const price = (v: number | null | undefined) => (v == null ? "–" : nf2.format(v));

export const pct = (v: number | null | undefined, digits = 2, sign = true) => {
  if (v == null) return "–";
  const s = (v * 100).toFixed(digits);
  return `${sign && v > 0 ? "+" : ""}${s}%`;
};

export const signed = (v: number | null | undefined) =>
  v == null ? "–" : `${v > 0 ? "+" : ""}${nf2.format(v)}`;

export const compact = (v: number | null | undefined) => {
  if (v == null) return "–";
  const abs = Math.abs(v);
  if (abs >= 1e12) return `${(v / 1e12).toFixed(2)}T`;
  if (abs >= 1e9) return `${(v / 1e9).toFixed(2)}B`;
  if (abs >= 1e6) return `${(v / 1e6).toFixed(1)}M`;
  if (abs >= 1e3) return `${(v / 1e3).toFixed(1)}K`;
  return String(Math.round(v));
};

export const date = (iso: string) =>
  new Date(iso).toLocaleDateString("en-GB", { day: "numeric", month: "short", year: "numeric" });

export const trendClass = (v: number | null | undefined) =>
  v == null || v === 0 ? "muted" : v > 0 ? "up" : "down";

/** CSS class of an AI label pill: "Strong Buy" -> "strong-buy", "HOLD" -> "hold". */
export const labelClass = (l: string | null | undefined) => (l ?? "hold").toLowerCase().replace(" ", "-");
