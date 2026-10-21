import { Search } from "lucide-react";
import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { useSymbols } from "../api/hooks";

export function SearchBox() {
  const [q, setQ] = useState("");
  const [debounced, setDebounced] = useState("");
  const [open, setOpen] = useState(false);
  const [hl, setHl] = useState(0);
  const navigate = useNavigate();

  useEffect(() => {
    const t = setTimeout(() => setDebounced(q.trim()), 150);
    return () => clearTimeout(t);
  }, [q]);

  const { data } = useSymbols(debounced, 8);
  const results = debounced ? data ?? [] : [];

  const go = (symbol: string) => {
    navigate(`/stocks/${symbol}`);
    setQ("");
    setOpen(false);
  };

  return (
    <div className="search">
      <Search size={18} />
      <input
        value={q}
        placeholder="Search stock (e.g. MCB, HUBC, OGDC)"
        onChange={(e) => {
          setQ(e.target.value);
          setOpen(true);
          setHl(0);
        }}
        onFocus={() => setOpen(true)}
        onBlur={() => setTimeout(() => setOpen(false), 150)}
        onKeyDown={(e) => {
          if (e.key === "ArrowDown") setHl((i) => Math.min(i + 1, results.length - 1));
          if (e.key === "ArrowUp") setHl((i) => Math.max(i - 1, 0));
          if (e.key === "Enter" && results[hl]) go(results[hl].symbol);
          if (e.key === "Escape") setOpen(false);
        }}
      />
      {open && results.length > 0 && (
        <div className="search-results">
          {results.map((r, i) => (
            <button key={r.symbol} className={i === hl ? "hl" : ""} onMouseDown={() => go(r.symbol)}>
              <b>{r.symbol}</b>
              <span>{r.company_name}</span>
              <span className="small muted" style={{ marginLeft: "auto" }}>{r.sector}</span>
            </button>
          ))}
        </div>
      )}
    </div>
  );
}
