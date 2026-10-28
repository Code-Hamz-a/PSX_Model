import type { LucideIcon } from "lucide-react";
import {
  Bell, Briefcase, ChartNoAxesColumn, CircleHelp, Crown, Download, Lock, Moon, Star, Target, User, Wallet,
} from "lucide-react";
import { useMemo } from "react";
import { Link } from "react-router-dom";
import { usePortfolioValuation } from "./Portfolio";
import { ProfileCard, ToggleRow } from "./Settings";
import { signed } from "../lib/format";
import { useTheme, useWatchlist } from "../lib/storage";
import { exportLocalData, useAlerts } from "../lib/stores";

const MENU: Array<[string, string, LucideIcon]> = [
  ["/profile", "Profile", User], ["/settings", "Account Settings", Lock], ["/settings", "Subscription", Crown],
  ["/settings", "Notifications", Bell], ["/settings", "Security", Lock], ["/settings", "Trading Preferences", ChartNoAxesColumn],
  ["/help", "Help & Support", CircleHelp],
];

export function Profile() {
  const { theme, toggle } = useTheme();
  return (
    <div className="profile-layout">
      <aside className="card account-menu">
        <h3>My Account</h3>
        {MENU.map(([to, label, Icon]) => (
          <Link key={label} to={to} className={label === "Profile" ? "on" : ""}><Icon size={17} /> {label}</Link>
        ))}
        <div className="account-menu-foot">
          <ToggleRow label="Dark Mode" on={theme === "dark"} onChange={toggle} />
        </div>
      </aside>
      <div style={{ minWidth: 0 }}>
        <h1 className="page-title">Profile Information</h1>
        <div className="page-sub">Manage your personal details and see your activity</div>
        <ProfileCard />
        <TradingStats />
        <h2 className="section-title">Quick Actions</h2>
        <div className="grid quick-actions">
          <Link className="card quick" to="/portfolio"><Briefcase size={20} /><b>Virtual Portfolio</b></Link>
          <Link className="card quick" to="/alerts"><Bell size={20} /><b>Manage Alerts</b></Link>
          <Link className="card quick" to="/settings"><Moon size={20} /><b>Notification Settings</b></Link>
          <button className="card quick" onClick={downloadData}><Download size={20} /><b>Download My Data</b></button>
        </div>
      </div>
    </div>
  );
}

function downloadData() {
  const a = document.createElement("a");
  a.href = URL.createObjectURL(new Blob([exportLocalData()], { type: "application/json" }));
  a.download = "stocknova-data.json";
  a.click();
}

/** Activity from the virtual portfolio (paper trading in this browser). */
function TradingStats() {
  const { portfolio, v } = usePortfolioValuation();
  const { symbols } = useWatchlist();
  const { alerts } = useAlerts();
  const stats = useMemo(() => {
    const trades = portfolio.trades.filter((t) => t.side === "BUY" || t.side === "SELL");
    const sells = trades.filter((t) => t.side === "SELL" && t.realized != null);
    return {
      trades: trades.length,
      winRate: sells.length ? sells.filter((t) => (t.realized ?? 0) > 0).length / sells.length : null,
      closed: sells.length,
    };
  }, [portfolio.trades]);
  return (
    <>
      <h2 className="section-title">Trading Statistics</h2>
      <div className="small muted" style={{ marginTop: -8, marginBottom: 12 }}>From your virtual portfolio (paper trading)</div>
      <div className="grid quick-actions">
        <Stat icon={ChartNoAxesColumn} label="Total Trades" value={String(stats.trades)} sub="buy and sell orders" />
        <Stat icon={Target} label="Win Rate" value={stats.winRate != null ? `${(stats.winRate * 100).toFixed(1)}%` : "–"} sub={`${stats.closed} closed sells`} />
        <Stat icon={Wallet} label="Total P&L" value={`${signed(v.totalPnl)} PKR`} sub="incl. open positions" tone={v.totalPnl >= 0 ? "up" : "down"} />
        <Stat icon={Star} label="Active Watchlist" value={String(symbols.length)} sub={`${alerts.filter((a) => a.active).length} active alerts`} />
      </div>
    </>
  );
}

function Stat({ icon: Icon, label, value, sub, tone }: { icon: LucideIcon; label: string; value: string; sub: string; tone?: string }) {
  return (
    <div className="card stat-box">
      <Icon size={20} />
      <div className="small muted">{label}</div>
      <b className={tone}>{value}</b>
      <div className="small muted">{sub}</div>
    </div>
  );
}
