import { useMemo } from "react";
import { useAnnouncements, useNews, useScreener } from "../api/hooks";
import { ALERT_TYPES, isTriggered, useAlerts, usePrefs, useReadNotifications } from "./stores";
import { useWatchlist } from "./storage";
import { pct, price } from "./format";

export type NotificationKind = "price" | "ai" | "news" | "announcement";

export interface AppNotification {
  id: string;
  kind: NotificationKind;
  title: string;
  body: string;
  time: string;
  link?: string;
  external?: boolean;
  tone: "up" | "down" | "info" | "ai";
}

/**
 * Notifications built from data we already have, for the stocks the user follows:
 * triggered price alerts (latest session), strong AI signals on watchlist stocks, news that
 * names them, and their PSX announcements. Settings > Notifications turns kinds on/off.
 */
export function useNotifications() {
  const screener = useScreener();
  const { symbols: watchlist } = useWatchlist();
  const { alerts } = useAlerts();
  const prefs = usePrefs();
  const news = useNews(undefined, 80);
  const announcements = useAnnouncements(watchlist, 20);
  const { read, markRead } = useReadNotifications();

  const items = useMemo(() => {
    const out: AppNotification[] = [];
    const rows = new Map((screener.data?.items ?? []).map((r) => [r.symbol, r]));
    const asOf = screener.data?.as_of ?? "";

    if (prefs.notify.price) {
      for (const a of alerts.filter((x) => x.active)) {
        const q = rows.get(a.symbol);
        if (!q || !isTriggered(a, q)) continue;
        const t = ALERT_TYPES[a.type];
        out.push({
          id: `alert-${a.id}-${asOf}`, kind: "price", time: asOf, link: `/stocks/${a.symbol}`,
          tone: a.type.endsWith("BELOW") ? "down" : "up",
          title: `${a.symbol} - ${t.label} alert triggered`,
          body: `${t.hint} ${a.value.toLocaleString()} ${t.unit}. Close ${price(q.close)} (${pct(q.change_pct)}), volume ${q.volume.toLocaleString()}.`,
        });
      }
    }
    if (prefs.notify.ai) {
      for (const s of watchlist) {
        const q = rows.get(s);
        if (!q?.signal_5 || q.signal_5 === "HOLD") continue;
        out.push({
          id: `ai-${s}-${q.signal_5}-${asOf}`, kind: "ai", time: asOf, link: `/stocks/${s}`, tone: "ai",
          title: `AI Signal: ${s} ${q.signal_5}`,
          body: `The AI ensemble rates ${s} ${q.signal_5} for the next 5 sessions (${((q.prob_5 ?? 0) * 100).toFixed(0)}% chance to beat the median stock).`,
        });
      }
    }
    if (prefs.notify.news) {
      for (const n of news.data?.items ?? []) {
        const mine = n.symbols.filter((s) => watchlist.includes(s));
        if (!mine.length && n.category !== "PSX") continue;
        out.push({
          id: `news-${n.id}`, kind: "news", time: n.published, link: n.link, external: true,
          tone: n.sentiment === "Positive" ? "up" : n.sentiment === "Negative" ? "down" : "info",
          title: mine.length ? `News: ${mine.join(", ")}` : "Market News", body: n.title,
        });
      }
      for (const a of announcements.data ?? []) {
        out.push({
          id: `ann-${a.symbol}-${a.date}-${a.title}`, kind: "announcement", time: a.date,
          link: a.pdf_url ?? `/stocks/${a.symbol}`, external: !!a.pdf_url, tone: "info",
          title: `Company Announcement: ${a.symbol}`, body: `${a.category ? `${a.category}: ` : ""}${a.title}`,
        });
      }
    }
    return out.sort((a, b) => b.time.localeCompare(a.time));
  }, [screener.data, alerts, watchlist, prefs.notify, news.data, announcements.data]);

  const unread = items.filter((n) => !read.includes(n.id));
  return {
    items, unread, isRead: (id: string) => read.includes(id),
    markAllRead: () => markRead(items.map((n) => n.id)),
    markRead: (id: string) => markRead([id]),
    loading: screener.isLoading,
  };
}
