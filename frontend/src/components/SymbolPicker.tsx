import { useEffect, useState } from "react";
import { useSymbols } from "../api/hooks";

/** Compact symbol input with suggestions; calls onSelect with the chosen symbol. */
export function SymbolPicker({ onSelect, placeholder = "Change symbol…" }: {
  onSelect: (symbol: string) => void;
  placeholder?: string;
}) {
  const [q, setQ] = useState("");
  const [debounced, setDebounced] = useState("");
  const [open, setOpen] = useState(false);
  useEffect(() => {
    const t = setTimeout(() => setDebounced(q.trim()), 150);
    return () => clearTimeout(t);
  }, [q]);
  const { data } = useSymbols(debounced, 6);
  const results = debounced ? data ?? [] : [];

  const pick = (s: string) => {
    onSelect(s);
    setQ("");
    setOpen(false);
  };

  return (
    <div className="search" style={{ maxWidth: 220, flex: "none" }}>
      <input
        className="input" style={{ paddingLeft: 10 }} value={q} placeholder={placeholder}
        onChange={(e) => { setQ(e.target.value); setOpen(true); }}
        onBlur={() => setTimeout(() => setOpen(false), 150)}
        onKeyDown={(e) => e.key === "Enter" && results[0] && pick(results[0].symbol)}
      />
      {open && results.length > 0 && (
        <div className="search-results">
          {results.map((r) => (
            <button key={r.symbol} onMouseDown={() => pick(r.symbol)}>
              <b>{r.symbol}</b> <span className="small muted">{r.company_name}</span>
            </button>
          ))}
        </div>
      )}
    </div>
  );
}
