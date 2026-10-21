import { useCallback, useEffect, useState, useSyncExternalStore } from "react";

/** localStorage-backed state for per-browser preferences (theme, watchlist). */
export function useStoredState<T>(key: string, initial: T) {
  const [value, setValue] = useState<T>(() => {
    try {
      const raw = localStorage.getItem(key);
      return raw ? (JSON.parse(raw) as T) : initial;
    } catch {
      return initial;
    }
  });
  useEffect(() => {
    try {
      localStorage.setItem(key, JSON.stringify(value));
    } catch {
      /* storage unavailable (private mode); keep in memory only */
    }
  }, [key, value]);
  return [value, setValue] as const;
}

export type Theme = "dark" | "light";

export function useTheme() {
  const [theme, setTheme] = useStoredState<Theme>("psx-ai.theme", "dark");
  useEffect(() => {
    document.documentElement.dataset.theme = theme;
  }, [theme]);
  const toggle = useCallback(() => setTheme((t) => (t === "dark" ? "light" : "dark")), [setTheme]);
  return { theme, toggle };
}

// The watchlist is shared by many components, so it lives in one module-level store.
const WATCHLIST_KEY = "psx-ai.watchlist";
const DEFAULT_WATCHLIST = ["MCB", "HBL", "OGDC", "LUCK", "PPL"];
let watchlist: string[] = (() => {
  try {
    const raw = localStorage.getItem(WATCHLIST_KEY);
    return raw ? (JSON.parse(raw) as string[]) : DEFAULT_WATCHLIST;
  } catch {
    return DEFAULT_WATCHLIST;
  }
})();
const listeners = new Set<() => void>();

function setWatchlist(next: string[]) {
  watchlist = next;
  try {
    localStorage.setItem(WATCHLIST_KEY, JSON.stringify(next));
  } catch {
    /* keep in memory only */
  }
  listeners.forEach((l) => l());
}

export function useWatchlist() {
  const symbols = useSyncExternalStore(
    (l) => (listeners.add(l), () => listeners.delete(l)),
    () => watchlist,
  );
  const has = (s: string) => symbols.includes(s);
  const toggle = (s: string) =>
    setWatchlist(symbols.includes(s) ? symbols.filter((x) => x !== s) : [...symbols, s]);
  return { symbols, has, toggle };
}
