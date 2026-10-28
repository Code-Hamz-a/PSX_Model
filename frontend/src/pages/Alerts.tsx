import type { LucideIcon } from "lucide-react";
import { ArrowDown, ArrowRight, ArrowUp, Bell, BellRing, Building2, Newspaper, Plus, Sparkles, Trash2, X } from "lucide-react";
import { useMemo, useState } from "react";
import { Link } from "react-router-dom";
import { useScreener } from "../api/hooks";
import { SymbolPicker } from "../components/SymbolPicker";
import { Async } from "../components/ui";
import { price } from "../lib/format";
import { type AppNotification, type NotificationKind, useNotifications } from "../lib/notifications";
import { ALERT_TYPES, type AlertType, isTriggered, useAlerts } from "../lib/stores";

const FILTERS: Array<[string, NotificationKind[] | null]> = [
  ["All", null], ["Price Alerts", ["price"]], ["News", ["news", "announcement"]], ["AI Signals", ["ai"]],
];
const KIND_ICON: Record<NotificationKind, LucideIcon> = { price: BellRing, ai: Sparkles, news: Newspaper, announcement: Building2 };

export function Alerts() {
  const screener = useScreener();
  const { alerts, remove, toggle } = useAlerts();
  const [creating, setCreating] = useState(false);
  const quotes = useMemo(() => new Map((screener.data?.items ?? []).map((r) => [r.symbol, r])), [screener.data]);

  return (
    <>
      <div className="page-head">
        <div className="title-with-icon">
          <Bell size={30} />
          <div>
            <h1 className="page-title">Alerts &amp; Notifications</h1>
            <div className="page-sub">Price alerts checked against each day's closing data, plus news and AI insights for your watchlist.</div>
          </div>
        </div>
        <button className="btn-outline" onClick={() => setCreating(true)}><Plus size={16} /> Create New Alert</button>
      </div>

      {creating && <NewAlert onClose={() => setCreating(false)} />}

      <div className="grid row-alerts">
        <section className="card">
          <div className="card-head"><h3>Active Alerts</h3><span className="right small muted">{alerts.filter((a) => a.active).length} active</span></div>
          <Async query={screener} height={300}>
            {() => alerts.length === 0 ? (
              <div className="empty">No alerts yet. Create one to get notified when a stock crosses a price, moves sharply or becomes oversold.</div>
            ) : (
              <div style={{ overflowX: "auto" }}>
                <table className="alert-table">
                  <thead>
                    <tr><th>Stock</th><th>Alert Type</th><th>Condition</th><th className="num">Latest</th><th>Status</th><th /></tr>
                  </thead>
                  <tbody>
                    {alerts.map((a) => {
                      const q = quotes.get(a.symbol);
                      const t = ALERT_TYPES[a.type];
                      const hit = a.active && isTriggered(a, q);
                      const Arrow = a.type.endsWith("BELOW") ? ArrowDown : ArrowUp;
                      return (
                        <tr key={a.id}>
                          <td>
                            <Link to={`/stocks/${a.symbol}`} className="sym-cell">
                              <span className="logo-mini">{a.symbol.slice(0, 4)}</span>
                              <span><b>{a.symbol}</b><div className="small muted">{q?.company_name}</div></span>
                            </Link>
                          </td>
                          <td><span className={`type-chip ${a.type.toLowerCase()}`}><Arrow size={13} /> {t.label}</span></td>
                          <td>{a.type.endsWith("BELOW") ? "<" : ">"} {a.value.toLocaleString()} {t.unit}</td>
                          <td className="num">{latestFor(a.type, q)}</td>
                          <td>
                            <button className={`status-chip ${hit ? "hit" : a.active ? "on" : "off"}`} onClick={() => toggle(a.id)} title="Click to pause / resume">
                              {hit ? "Triggered" : a.active ? "Active" : "Paused"}
                            </button>
                          </td>
                          <td className="row-actions"><button title="Delete alert" onClick={() => remove(a.id)}><Trash2 size={16} /></button></td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>
            )}
          </Async>
          <div className="note">PSX publishes prices once a day after the close, so alerts are checked against the latest session (data as of {screener.data?.as_of ?? "…"}), not live ticks.</div>
        </section>
        <NotificationsPanel />
      </div>
    </>
  );
}

function latestFor(type: AlertType, q: { close: number; change_pct: number | null; volume: number; rsi_14: number | null } | undefined) {
  if (!q) return "–";
  if (type.startsWith("PRICE")) return price(q.close);
  if (type.startsWith("CHANGE")) return q.change_pct != null ? `${(q.change_pct * 100).toFixed(2)}%` : "–";
  if (type === "VOLUME_ABOVE") return q.volume.toLocaleString();
  return q.rsi_14 != null ? q.rsi_14.toFixed(0) : "–";
}

function NewAlert({ onClose }: { onClose: () => void }) {
  const { add } = useAlerts();
  const [symbol, setSymbol] = useState("");
  const [type, setType] = useState<AlertType>("PRICE_ABOVE");
  const [value, setValue] = useState("");
  const ok = symbol && value !== "" && Number.isFinite(Number(value));
  return (
    <section className="card new-alert">
      <div className="card-head"><h3>New Alert</h3><button className="right icon-plain" onClick={onClose}><X size={18} /></button></div>
      <div className="form-row">
        <label>Stock<div className="picked">{symbol ? <b>{symbol}</b> : <SymbolPicker placeholder="Search symbol…" onSelect={setSymbol} />}</div></label>
        <label>Alert type
          <select value={type} onChange={(e) => setType(e.target.value as AlertType)}>
            {(Object.keys(ALERT_TYPES) as AlertType[]).map((t) => <option key={t} value={t}>{ALERT_TYPES[t].label}</option>)}
          </select>
        </label>
        <label>{ALERT_TYPES[type].hint} ({ALERT_TYPES[type].unit})
          <input className="input" type="number" value={value} onChange={(e) => setValue(e.target.value)} placeholder="Value" />
        </label>
        <button className="btn-primary" disabled={!ok} onClick={() => { add({ symbol, type, value: Number(value) }); onClose(); }}>Create Alert</button>
      </div>
    </section>
  );
}

function NotificationsPanel() {
  const { items, isRead, markAllRead, markRead } = useNotifications();
  const [filter, setFilter] = useState(0);
  const kinds = FILTERS[filter][1];
  const shown = items.filter((n) => !kinds || kinds.includes(n.kind)).slice(0, 40);
  return (
    <section className="card notif-panel">
      <div className="card-head">
        <h3 style={{ display: "flex", gap: 8, alignItems: "center" }}><Bell size={20} /> Notifications</h3>
        <button className="right link-btn" onClick={markAllRead}>Mark all as read</button>
      </div>
      <div className="mini-tabs">
        {FILTERS.map(([label], i) => <button key={label} className={i === filter ? "on" : ""} onClick={() => setFilter(i)}>{label}</button>)}
      </div>
      <div className="notif-list">
        {shown.length === 0 && <div className="empty small">Nothing yet. Notifications come from your alerts, watchlist stocks and PSX news.</div>}
        {shown.map((n) => <NotificationRow key={n.id} n={n} unread={!isRead(n.id)} onOpen={() => markRead(n.id)} />)}
      </div>
    </section>
  );
}

function NotificationRow({ n, unread, onOpen }: { n: AppNotification; unread: boolean; onOpen: () => void }) {
  const Icon = KIND_ICON[n.kind];
  const when = n.time.length > 10 ? new Date(n.time).toLocaleString([], { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" }) : n.time;
  const details = n.link && (n.external
    ? <a href={n.link} target="_blank" rel="noreferrer" onClick={onOpen}>View details <ArrowRight size={12} /></a>
    : <Link to={n.link} onClick={onOpen}>View details <ArrowRight size={12} /></Link>);
  return (
    <div className={`notif${unread ? " unread" : ""}`}>
      <span className={`notif-icon ${n.tone}`}><Icon size={15} /></span>
      <div style={{ minWidth: 0, flex: 1 }}>
        <div className="notif-head"><b>{n.title}</b><span className="small muted">{when}</span></div>
        <div className="small muted">{n.body}</div>
        {details && <div className="small">{details}</div>}
      </div>
    </div>
  );
}
