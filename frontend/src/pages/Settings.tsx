import type { LucideIcon } from "lucide-react";
import {
  Bell, ChartNoAxesColumn, ChevronRight, CircleHelp, Crown, Database, Download, Headphones, Lock, Moon, Pencil,
  Settings as SettingsIcon, Shield, Sun, Trash2, User,
} from "lucide-react";
import { type ReactNode, useState } from "react";
import { Link } from "react-router-dom";
import { useTheme } from "../lib/storage";
import {
  ACCENTS, type Preferences, type Profile, clearLocalData, exportLocalData, initials, prefsStore, profileStore,
  usePrefs, useProfile,
} from "../lib/stores";

export const APP_VERSION = "StockNova AI Investor v0.1.0";

const SECTIONS: Array<[string, string, LucideIcon]> = [
  ["account", "Account Settings", User], ["privacy", "Data & Privacy", Database], ["plan", "Subscription", Crown],
  ["notifications", "Notifications", Bell], ["security", "Security", Shield], ["trading", "Trading Preferences", ChartNoAxesColumn],
  ["appearance", "Appearance", Moon],
];

const setPrefs = (patch: Partial<Preferences>) => prefsStore.set((p) => ({ ...p, ...patch }));

export function Settings() {
  const prefs = usePrefs();
  const go = (id: string) => document.getElementById(`set-${id}`)?.scrollIntoView({ behavior: "smooth", block: "start" });
  return (
    <>
      <PageHeader icon={SettingsIcon} title="Settings" sub="Manage your account, preferences and security settings" />
      <div className="settings-grid">
        <nav className="card settings-nav">
          {SECTIONS.map(([id, label, Icon]) => <button key={id} onClick={() => go(id)}><Icon size={18} /> {label}</button>)}
          <Link to="/help"><Headphones size={18} /> Help &amp; Support</Link>
        </nav>
        <div className="settings-cards">
          <ProfileCard />
          <section className="card" id="set-plan">
            <CardHead icon={Crown} title="Account Plan" sub="Your current plan details" />
            <div className="plan-box"><b>Research Edition</b><span className="status-chip on">Active</span></div>
            <ul className="check-list small">
              <li>End-of-day PSX market data (published after the close)</li>
              <li>AI recommendations (LightGBM + LSTM ensemble)</li>
              <li>Watchlist, alerts and virtual portfolio</li>
              <li>News and PSX company filings</li>
            </ul>
            <div className="note">All features are free in this research build; there is no billing.</div>
          </section>
          <section className="card" id="set-notifications">
            <CardHead icon={Bell} title="Notification Preferences" sub="Choose what you see in Notifications" />
            {([
              ["price", "Price Alerts", "When your alerts' conditions are met"],
              ["ai", "AI Signals", "BUY / SELL signals on your watchlist stocks"],
              ["news", "News & Updates", "Market news and company announcements"],
              ["system", "System Notifications", "Data updates and app messages"],
            ] as const).map(([key, label, sub]) => (
              <ToggleRow key={key} label={label} sub={sub} on={prefs.notify[key]}
                onChange={(v) => setPrefs({ notify: { ...prefs.notify, [key]: v } })} />
            ))}
          </section>
          <Appearance prefs={prefs} />
          <section className="card" id="set-security">
            <CardHead icon={Lock} title="Security" sub="Keep your account safe and secure" />
            <ListRow label="Two-Factor Authentication (2FA)" sub="Available once sign-in is added" disabled />
            <ListRow label="Change Password" sub="Available once sign-in is added" disabled />
            <ListRow label="Login Activity" sub="Available once sign-in is added" disabled />
            <div className="note">This build has no user accounts: your data stays in this browser.</div>
          </section>
          <section className="card" id="set-trading">
            <CardHead icon={ChartNoAxesColumn} title="Trading Preferences" sub="Defaults for the virtual portfolio" />
            <SelectRow label="Default Order Type" value={prefs.orderType} options={["Market", "Limit"]} onChange={(v) => setPrefs({ orderType: v as Preferences["orderType"] })} />
            <SelectRow label="Risk Profile" value={prefs.risk} options={["Conservative", "Moderate", "Aggressive"]} onChange={(v) => setPrefs({ risk: v as Preferences["risk"] })} />
            <SelectRow label="Trading Mode" value={prefs.tradingMode} options={["Normal", "Advanced"]} onChange={(v) => setPrefs({ tradingMode: v as Preferences["tradingMode"] })} />
            <ToggleRow label="Confirm Orders" sub="Ask for confirmation before placing orders" on={prefs.confirmOrders} onChange={(v) => setPrefs({ confirmOrders: v })} />
          </section>
          <DataPrivacy />
        </div>
      </div>
      <section className="card settings-foot mt">
        <div><Headphones size={30} /><div><b>Need Help?</b><div className="small muted">Guides and answers for every page</div><Link className="btn-primary small-btn" to="/help">Help &amp; Support</Link></div></div>
        <div><SettingsIcon size={30} /><div><b>Version</b><div className="small muted">{APP_VERSION}</div></div></div>
        <div><Database size={30} /><div><b>Data sources</b><div className="small muted">PSX Data Portal · Dawn · Business Recorder</div></div></div>
      </section>
    </>
  );
}

export function PageHeader({ icon: Icon, title, sub, right }: { icon: LucideIcon; title: string; sub: string; right?: ReactNode }) {
  return (
    <div className="page-head">
      <div className="title-with-icon">
        <span className="hero-icon"><Icon size={28} /></span>
        <div>
          <h1 className="page-title">{title}</h1>
          <div className="page-sub">{sub}</div>
        </div>
      </div>
      {right}
    </div>
  );
}

function CardHead({ icon: Icon, title, sub, right }: { icon: LucideIcon; title: string; sub: string; right?: ReactNode }) {
  return (
    <div className="set-head">
      <Icon size={22} />
      <div style={{ flex: 1 }}><b>{title}</b><div className="small muted">{sub}</div></div>
      {right}
    </div>
  );
}

export function ToggleRow({ label, sub, on, onChange }: { label: string; sub?: string; on: boolean; onChange: (v: boolean) => void }) {
  return (
    <div className="set-row">
      <div><div>{label}</div>{sub && <div className="small muted">{sub}</div>}</div>
      <button className={`switch${on ? " on" : ""}`} role="switch" aria-checked={on} onClick={() => onChange(!on)}><span /></button>
    </div>
  );
}

function SelectRow({ label, value, options, onChange }: { label: string; value: string; options: string[]; onChange: (v: string) => void }) {
  return (
    <div className="set-row">
      <div>{label}</div>
      <select className="select-pill" value={value} onChange={(e) => onChange(e.target.value)}>
        {options.map((o) => <option key={o}>{o}</option>)}
      </select>
    </div>
  );
}

function ListRow({ label, sub, onClick, disabled, danger, icon: Icon = ChevronRight }: {
  label: string; sub: string; onClick?: () => void; disabled?: boolean; danger?: boolean; icon?: LucideIcon;
}) {
  return (
    <button className={`set-row list-row${danger ? " danger" : ""}`} disabled={disabled} onClick={onClick}>
      <div style={{ textAlign: "left" }}><div>{label}</div><div className="small muted">{sub}</div></div>
      <Icon size={17} />
    </button>
  );
}

export function ProfileCard() {
  const profile = useProfile();
  const [editing, setEditing] = useState(false);
  const [draft, setDraft] = useState<Profile>(profile);
  const field = (k: keyof Profile, label: string, type = "text") => (
    <label>{label}<input className="input" type={type} value={draft[k]} onChange={(e) => setDraft({ ...draft, [k]: e.target.value })} /></label>
  );
  return (
    <section className="card" id="set-account">
      <CardHead icon={User} title="Profile Information" sub="Update your personal details"
        right={!editing && <button className="btn-outline small-btn" onClick={() => { setDraft(profile); setEditing(true); }}><Pencil size={13} /> Edit Profile</button>} />
      {editing ? (
        <div className="profile-form">
          {field("name", "Full name")}{field("email", "Email", "email")}{field("phone", "Phone number", "tel")}{field("country", "Country")}
          <div style={{ display: "flex", gap: 8 }}>
            <button className="btn-primary small-btn" disabled={!draft.name.trim()} onClick={() => { profileStore.set({ ...draft, name: draft.name.trim() }); setEditing(false); }}>Save</button>
            <button className="btn-outline small-btn" onClick={() => setEditing(false)}>Cancel</button>
          </div>
        </div>
      ) : (
        <>
          <div className="profile-id">
            <div className="avatar big">{initials(profile.name)}</div>
            <div><b style={{ fontSize: 18 }}>{profile.name}</b><div className="small muted">{profile.email || "No email added"}</div><span className="status-chip on">{profile.plan}</span></div>
          </div>
          <div className="profile-facts small">
            <div><span className="muted">Phone</span>{profile.phone || "–"}</div>
            <div><span className="muted">Joined</span>{profile.joined}</div>
            <div><span className="muted">Country</span>{profile.country || "–"}</div>
          </div>
        </>
      )}
    </section>
  );
}

function Appearance({ prefs }: { prefs: Preferences }) {
  const { theme, toggle } = useTheme();
  return (
    <section className="card" id="set-appearance">
      <CardHead icon={Moon} title="Appearance" sub="Customise the look and feel" />
      <div className="seg-row">
        <button className={theme === "light" ? "on" : ""} onClick={() => theme !== "light" && toggle()}><Sun size={15} /> Light Mode</button>
        <button className={theme === "dark" ? "on" : ""} onClick={() => theme !== "dark" && toggle()}><Moon size={15} /> Dark Mode</button>
      </div>
      <div className="set-label">Accent Colour</div>
      <div className="swatches">
        {ACCENTS.map((c) => (
          <button key={c} className={prefs.accent === c ? "on" : ""} style={{ background: c }} onClick={() => setPrefs({ accent: c })} aria-label={`Accent ${c}`} />
        ))}
      </div>
      <div className="set-label">Font Size</div>
      <div className="seg-row">
        {(["small", "medium"] as const).map((f) => (
          <button key={f} className={prefs.fontSize === f ? "on" : ""} onClick={() => setPrefs({ fontSize: f })}>{f === "small" ? "Small" : "Medium"}</button>
        ))}
      </div>
    </section>
  );
}

function DataPrivacy() {
  const download = () => {
    const blob = new Blob([exportLocalData()], { type: "application/json" });
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = `stocknova-data-${new Date().toISOString().slice(0, 10)}.json`;
    a.click();
    URL.revokeObjectURL(a.href);
  };
  const reset = () => {
    if (window.confirm("Delete your watchlist, alerts, virtual portfolio, chat history and settings from this browser? This cannot be undone.")) {
      clearLocalData();
      window.location.reload();
    }
  };
  return (
    <section className="card" id="set-privacy">
      <CardHead icon={Database} title="Data & Privacy" sub="Manage your data and privacy" />
      <ListRow label="Data Usage" sub="Everything you save stays in this browser (localStorage)" disabled icon={CircleHelp} />
      <ListRow label="Export My Data" sub="Download watchlist, alerts, portfolio and settings (JSON)" onClick={download} icon={Download} />
      <ListRow label="Delete My Data" sub="Remove everything StockNova saved in this browser" onClick={reset} danger icon={Trash2} />
    </section>
  );
}
