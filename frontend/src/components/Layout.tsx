import { Bell, ChevronDown, Moon, Sun } from "lucide-react";
import { NavLink, Outlet, useLocation } from "react-router-dom";
import { useTheme } from "../lib/storage";
import { NAV } from "../nav";
import { SearchBox } from "./SearchBox";

const USER = { name: "Hamza Khan", plan: "Premium Plan" };

function Sidebar() {
  const { pathname } = useLocation();
  return (
    <aside className="sidebar">
      <div className="brand">
        <div className="brand-logo">AI</div>
        <div>
          <div className="brand-title">PSX <span>AI</span></div>
          <div className="brand-sub">Trading Assistant for Pakistan Stock Exchange</div>
        </div>
      </div>
      <nav className="nav">
        {NAV.map(({ label, path, icon: Icon, phase, children }) => children ? (
          <div key={path} className={`nav-group${pathname.startsWith(path) ? " open" : ""}`}>
            <NavLink to={children[0].path} className={pathname.startsWith(path) ? "active" : ""}>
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

function Header() {
  const { theme, toggle } = useTheme();
  const initials = USER.name.split(" ").map((p) => p[0]).join("");
  return (
    <header className="header">
      <SearchBox />
      <div className="header-right">
        <button className="icon-btn" title="Alerts (coming soon)">
          <Bell size={18} />
        </button>
        <button className="icon-btn" onClick={toggle} title="Toggle theme">
          {theme === "dark" ? <Sun size={18} /> : <Moon size={18} />}
        </button>
        <div className="avatar">{initials}</div>
        <div>
          <div style={{ fontWeight: 600 }}>{USER.name}</div>
          <div className="small muted">{USER.plan}</div>
        </div>
        <ChevronDown size={18} className="muted" />
      </div>
    </header>
  );
}

export function Layout() {
  return (
    <div className="app">
      <Sidebar />
      <div className="main">
        <Header />
        <main className="content">
          <Outlet />
          <p className="disclaimer">
            PSX AI is a research project. Predictions are statistical estimates, not investment
            advice. Data: Pakistan Stock Exchange daily market summaries.
          </p>
        </main>
      </div>
    </div>
  );
}

export const USER_FIRST_NAME = USER.name.split(" ")[0];
