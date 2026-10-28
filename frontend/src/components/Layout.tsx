import { Bell, ChevronDown, CircleHelp, Moon, Settings, Sun, User } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { Link, NavLink, Outlet, useLocation } from "react-router-dom";
import { useNotifications } from "../lib/notifications";
import { useTheme } from "../lib/storage";
import { applyPrefs, initials, usePrefs, useProfile } from "../lib/stores";
import { NAV } from "../nav";
import { Logo } from "./Logo";
import { SearchBox } from "./SearchBox";

function Sidebar() {
  const { pathname } = useLocation();
  return (
    <aside className="sidebar">
      <div className="brand">
        <Logo size={40} />
      </div>
      <nav className="nav">
        {NAV.map(({ label, path, icon: Icon, phase, children }) => children ? (
          <div key={path} className={`nav-group${children.some((c) => pathname.startsWith(c.path)) ? " open" : ""}`}>
            <NavLink to={children[0].path} className={children.some((c) => pathname.startsWith(c.path)) ? "active" : ""}>
              <Icon size={18} />
              {label}
            </NavLink>
            <div className="nav-sub">
              {children.map(({ label: l, path: p, icon: SubIcon }) => (
                <NavLink key={p} to={p}><SubIcon size={15} />{l}</NavLink>
              ))}
            </div>
          </div>
        ) : (
          <NavLink key={path} to={path} end={path === "/"}>
            <Icon size={18} />
            {label}
            {phase && <span className="soon">soon</span>}
          </NavLink>
        ))}
      </nav>
      <div className="premium mt">
        <b>Go Premium</b>
        Unlock advanced AI features, real-time alerts and in-depth insights.
      </div>
    </aside>
  );
}

function UserMenu() {
  const profile = useProfile();
  const [open, setOpen] = useState(false);
  const ref = useRef<HTMLDivElement>(null);
  const { pathname } = useLocation();
  useEffect(() => setOpen(false), [pathname]);
  useEffect(() => {
    const close = (e: MouseEvent) => { if (!ref.current?.contains(e.target as Node)) setOpen(false); };
    document.addEventListener("mousedown", close);
    return () => document.removeEventListener("mousedown", close);
  }, []);
  return (
    <div className="user-menu" ref={ref}>
      <button className="user-btn" onClick={() => setOpen((o) => !o)}>
        <div className="avatar">{initials(profile.name)}</div>
        <div style={{ textAlign: "left" }}>
          <div style={{ fontWeight: 600 }}>{profile.name}</div>
          <div className="small muted">{profile.plan}</div>
        </div>
        <ChevronDown size={18} className="muted" />
      </button>
      {open && (
        <div className="menu">
          <Link to="/profile"><User size={15} /> My Profile</Link>
          <Link to="/settings"><Settings size={15} /> Settings</Link>
          <Link to="/help"><CircleHelp size={15} /> Help &amp; Support</Link>
        </div>
      )}
    </div>
  );
}

function Header() {
  const { theme, toggle } = useTheme();
  const { unread } = useNotifications();
  return (
    <header className="header">
      <SearchBox />
      <div className="header-right">
        <Link className="icon-btn bell" to="/alerts" title="Alerts & notifications">
          <Bell size={18} />
          {unread.length > 0 && <span className="bell-count">{unread.length > 9 ? "9+" : unread.length}</span>}
        </Link>
        <button className="icon-btn" onClick={toggle} title="Toggle theme">
          {theme === "dark" ? <Sun size={18} /> : <Moon size={18} />}
        </button>
        <UserMenu />
      </div>
    </header>
  );
}

export function Layout() {
  const prefs = usePrefs();
  useEffect(() => applyPrefs(prefs), [prefs]);
  return (
    <div className="app">
      <Sidebar />
      <div className="main">
        <Header />
        <main className="content">
          <Outlet />
          <p className="disclaimer">
            StockNova is a research project. Predictions are statistical estimates, not investment
            advice. Data: Pakistan Stock Exchange daily market summaries.
          </p>
        </main>
      </div>
    </div>
  );
}
