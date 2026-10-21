import { Construction } from "lucide-react";
import { useState } from "react";
import { useLocation, useNavigate } from "react-router-dom";
import { useSymbols } from "../api/hooks";
import { Async, Card } from "../components/ui";
import { NAV } from "../nav";
import { WatchlistTable } from "./Dashboard";

export function Watchlist() {
  return (
    <>
      <h1 className="page-title">Watchlist &amp; Alerts</h1>
      <div className="page-sub">Saved in this browser. Price alerts are planned for a later phase.</div>
      <Card title="My Watchlist"><WatchlistTable /></Card>
    </>
  );
}

export function Companies() {
  const [q, setQ] = useState("");
  const [activeOnly, setActiveOnly] = useState(true);
  const list = useSymbols(q, 2000, activeOnly);
  const navigate = useNavigate();
  return (
    <>
      <h1 className="page-title">All Listed Companies</h1>
      <div className="page-sub">Every equity symbol in the dataset since 2014, including delisted ones.</div>
      <Card
        title={list.data ? `${list.data.length} companies` : "Companies"}
        right={
          <>
            <label className="small"><input type="checkbox" checked={activeOnly} onChange={(e) => setActiveOnly(e.target.checked)} /> Active only</label>
            <input className="input" placeholder="Filter…" value={q} onChange={(e) => setQ(e.target.value)} />
          </>
        }
      >
        <Async query={list} height={300}>
          {(rows) => (
            <table>
              <thead><tr><th>Symbol</th><th>Company</th><th>Sector</th><th>Status</th></tr></thead>
              <tbody>
                {rows.map((r) => (
                  <tr key={r.symbol} className="clickable" onClick={() => navigate(`/stocks/${r.symbol}`)}>
                    <td><b>{r.symbol}</b></td>
                    <td>{r.company_name}</td>
                    <td className="muted">{r.sector}</td>
                    <td className={r.is_active ? "up" : "muted"}>{r.is_active ? "Active" : "Delisted / suspended"}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </Async>
      </Card>
    </>
  );
}

export function ComingSoon() {
  const { pathname } = useLocation();
  const item = NAV.find((n) => n.path === pathname);
  return (
    <div className="empty" style={{ padding: 60 }}>
      <Construction size={36} />
      <h2 style={{ margin: "12px 0 6px" }}>{item?.label ?? "Page not found"}</h2>
      {item?.phase ? <div>This page is planned for <b>{item.phase}</b> of the roadmap.</div> : <div>Nothing here.</div>}
    </div>
  );
}
