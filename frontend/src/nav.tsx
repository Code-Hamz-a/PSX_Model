import type { LucideIcon } from "lucide-react";
import {
  Activity, ArrowLeftRight, Bell, Bot, BrainCircuit, Briefcase, Building2, Calculator, ChartColumn, ChartLine, CircleHelp, Coins,
  FileSpreadsheet, Filter, Gauge, LayoutDashboard, LayoutGrid, List, Newspaper, PieChart, Settings,
  Sparkles, Star, CandlestickChart, Timer, CalendarDays, CalendarRange,
} from "lucide-react";

export interface NavItem {
  label: string;
  path: string;
  icon: LucideIcon;
  /** Roadmap phase that delivers the page; undefined = available now. */
  phase?: string;
  children?: NavItem[];
}

export const NAV: NavItem[] = [
  { label: "Dashboard", path: "/", icon: LayoutDashboard },
  { label: "Market Overview", path: "/market", icon: ChartLine },
  { label: "Stock Screener", path: "/screener", icon: Filter },
  { label: "Stock Details", path: "/stocks", icon: FileSpreadsheet },
  { label: "AI Recommendation", path: "/recommendations", icon: Sparkles },
  { label: "Portfolio (Virtual)", path: "/portfolio", icon: Briefcase },
  { label: "Buy & Sell", path: "/buy-sell", icon: ArrowLeftRight },
  {
    label: "Watchlist & Alerts", path: "/watchlist", icon: Star,
    children: [
      { label: "My Watchlist", path: "/watchlist", icon: Star },
      { label: "Alerts & Notifications", path: "/alerts", icon: Bell },
    ],
  },
  { label: "Model Performance", path: "/model", icon: Gauge },
  { label: "Sectors Performance", path: "/sectors", icon: PieChart },
  { label: "PSX Top Dividends", path: "/dividends", icon: Coins },
  { label: "AI Chat Bot", path: "/chat", icon: Bot },
  { label: "News & Research", path: "/news", icon: Newspaper },
  { label: "AI Prediction", path: "/prediction", icon: BrainCircuit },
  { label: "Company Workspace", path: "/workspace", icon: Building2, phase: "Phase 6" },
  { label: "Fundamental Analysis", path: "/fundamentals", icon: Calculator },
  { label: "Financial Statements", path: "/financials", icon: ChartColumn },
  {
    label: "Trading", path: "/trading", icon: CandlestickChart,
    children: [
      { label: "Intraday Trading", path: "/trading/intraday", icon: Timer },
      { label: "Monthly Trading", path: "/trading/monthly", icon: CalendarDays },
      { label: "Yearly Trading", path: "/trading/yearly", icon: CalendarRange },
    ],
  },
  { label: "Technical Analysis", path: "/technical", icon: Activity },
  { label: "Heat Map", path: "/heatmap", icon: LayoutGrid },
  { label: "All Listed Companies", path: "/companies", icon: List },
  { label: "Settings", path: "/settings", icon: Settings },
  { label: "Help & Support", path: "/help", icon: CircleHelp },
];
