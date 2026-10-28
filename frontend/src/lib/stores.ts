import { useSyncExternalStore } from "react";

/**
 * Small localStorage-backed stores shared by several components (profile, settings, alerts,
 * favourites). There is no user account on the server yet, so everything lives in this browser.
 */
function createStore<T>(key: string, initial: T) {
  let value: T = (() => {
    try {
      const raw = localStorage.getItem(key);
      if (!raw) return initial;
      const saved = JSON.parse(raw);
      if (Array.isArray(initial)) return (Array.isArray(saved) ? saved : initial) as T;
      return { ...initial, ...saved };
    } catch {
      return initial;
    }
  })();
  const listeners = new Set<() => void>();
  const set = (next: T | ((v: T) => T)) => {
    value = typeof next === "function" ? (next as (v: T) => T)(value) : next;
    try {
      localStorage.setItem(key, JSON.stringify(value));
    } catch {
      /* storage unavailable: keep in memory only */
    }
    listeners.forEach((l) => l());
  };
  const use = () => useSyncExternalStore((l) => (listeners.add(l), () => listeners.delete(l)), () => value);
  return { use, set, get: () => value };
}

// ---------- profile ----------
export interface Profile {
  name: string;
  email: string;
  phone: string;
  country: string;
  plan: string;
  joined: string;
}

export const profileStore = createStore<Profile>("stocknova.profile", {
  name: "Hamza Khan",
  email: "",
  phone: "",
  country: "Pakistan",
  plan: "Premium Plan",
  joined: new Date().toISOString().slice(0, 10),
});
export const useProfile = profileStore.use;
// Remember the first visit as the join date.
if (!localStorage.getItem("stocknova.profile")) profileStore.set((p) => p);

export const initials = (name: string) =>
  name.split(/\s+/).filter(Boolean).slice(0, 2).map((p) => p[0].toUpperCase()).join("") || "?";

// ---------- preferences ----------
export const ACCENTS = ["#16a34a", "#22c55e", "#8b5cf6", "#3b82f6", "#d946ef"] as const;

export interface Preferences {
  notify: { price: boolean; ai: boolean; news: boolean; system: boolean };
  accent: string;
  fontSize: "small" | "medium";
  orderType: "Market" | "Limit";
  risk: "Conservative" | "Moderate" | "Aggressive";
  tradingMode: "Normal" | "Advanced";
  confirmOrders: boolean;
}

export const prefsStore = createStore<Preferences>("stocknova.prefs", {
  notify: { price: true, ai: true, news: true, system: true },
  accent: ACCENTS[0],
  fontSize: "medium",
  orderType: "Market",
  risk: "Moderate",
  tradingMode: "Normal",
  confirmOrders: true,
});
export const usePrefs = prefsStore.use;

/** Apply accent colour and font size to the page (called once from the layout). */
export function applyPrefs(p: Preferences) {
  const root = document.documentElement;
  root.style.setProperty("--brand", p.accent);
  root.style.fontSize = p.fontSize === "small" ? "14px" : "";
}

// ---------- favourites (starred watchlist stocks) ----------
const favStore = createStore<string[]>("stocknova.favourites", []);
export function useFavourites() {
  const favs = favStore.use();
  return {
    favs,
    isFav: (s: string) => favs.includes(s),
    toggleFav: (s: string) => favStore.set((f) => (f.includes(s) ? f.filter((x) => x !== s) : [...f, s])),
  };
}

// ---------- price alerts ----------
export type AlertType = "PRICE_ABOVE" | "PRICE_BELOW" | "CHANGE_ABOVE" | "CHANGE_BELOW" | "VOLUME_ABOVE" | "RSI_BELOW" | "RSI_ABOVE";

export const ALERT_TYPES: Record<AlertType, { label: string; unit: string; hint: string }> = {
  PRICE_ABOVE: { label: "Price Above", unit: "PKR", hint: "Close price rises above" },
  PRICE_BELOW: { label: "Price Below", unit: "PKR", hint: "Close price falls below" },
  CHANGE_ABOVE: { label: "% Change Up", unit: "%", hint: "Daily change is at least +" },
  CHANGE_BELOW: { label: "% Change Down", unit: "%", hint: "Daily change is at most -" },
  VOLUME_ABOVE: { label: "Volume Surge", unit: "shares", hint: "Volume traded is above" },
  RSI_BELOW: { label: "RSI Oversold", unit: "RSI", hint: "RSI (14) falls below" },
  RSI_ABOVE: { label: "RSI Overbought", unit: "RSI", hint: "RSI (14) rises above" },
};

export interface PriceAlert {
  id: string;
  symbol: string;
  type: AlertType;
  value: number;
  active: boolean;
  created: string;
}

export interface AlertQuote {
  close: number;
  change_pct: number | null;
  volume: number;
  rsi_14: number | null;
}

/** Does the latest session meet the alert's condition? */
export function isTriggered(a: PriceAlert, q: AlertQuote | undefined): boolean {
  if (!q) return false;
  switch (a.type) {
    case "PRICE_ABOVE": return q.close > a.value;
    case "PRICE_BELOW": return q.close < a.value;
    case "CHANGE_ABOVE": return q.change_pct != null && q.change_pct * 100 >= a.value;
    case "CHANGE_BELOW": return q.change_pct != null && q.change_pct * 100 <= -Math.abs(a.value);
    case "VOLUME_ABOVE": return q.volume > a.value;
    case "RSI_BELOW": return q.rsi_14 != null && q.rsi_14 < a.value;
    case "RSI_ABOVE": return q.rsi_14 != null && q.rsi_14 > a.value;
  }
}

const alertStore = createStore<PriceAlert[]>("stocknova.alerts", []);
export function useAlerts() {
  const alerts = alertStore.use();
  return {
    alerts,
    add: (a: Omit<PriceAlert, "id" | "created" | "active">) =>
      alertStore.set((all) => [...all, { ...a, id: `${Date.now()}`, created: new Date().toISOString(), active: true }]),
    remove: (id: string) => alertStore.set((all) => all.filter((a) => a.id !== id)),
    toggle: (id: string) => alertStore.set((all) => all.map((a) => (a.id === id ? { ...a, active: !a.active } : a))),
  };
}

// ---------- notifications read state ----------
const readStore = createStore<string[]>("stocknova.notifications.read", []);
export function useReadNotifications() {
  const read = readStore.use();
  return {
    read,
    markRead: (ids: string[]) => readStore.set((r) => Array.from(new Set([...r, ...ids])).slice(-500)),
  };
}

// ---------- local data export / reset (Settings > Data & Privacy) ----------
export function exportLocalData(): string {
  const out: Record<string, unknown> = {};
  for (let i = 0; i < localStorage.length; i++) {
    const k = localStorage.key(i)!;
    if (k.startsWith("stocknova.") || k.startsWith("psx-ai.")) {
      try { out[k] = JSON.parse(localStorage.getItem(k)!); } catch { out[k] = localStorage.getItem(k); }
    }
  }
  return JSON.stringify(out, null, 2);
}

export function clearLocalData() {
  const keys: string[] = [];
  for (let i = 0; i < localStorage.length; i++) {
    const k = localStorage.key(i)!;
    if (k.startsWith("stocknova.") || k.startsWith("psx-ai.")) keys.push(k);
  }
  keys.forEach((k) => localStorage.removeItem(k));
}
