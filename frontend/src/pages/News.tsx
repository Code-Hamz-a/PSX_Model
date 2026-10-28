import { ArrowRight, Clock, Download, FileText, Lightbulb, Newspaper } from "lucide-react";
import { useMemo, useState } from "react";
import { Link } from "react-router-dom";
import { useAnnouncements, useNews, usePredictions } from "../api/hooks";
import type { Announcement, NewsItem } from "../api/types";
import { Async } from "../components/ui";
import { date } from "../lib/format";

const TABS = ["Latest News", "Company News", "Sectors News", "Research Reports"] as const;
type Tab = (typeof TABS)[number];
const CHIPS = ["All", "PSX", "Economy", "Corporate", "Sectors", "Global"];

function timeAgo(iso: string) {
  const mins = Math.max(1, Math.round((Date.now() - new Date(iso).getTime()) / 60000));
  if (mins < 60) return `${mins} min ago`;
  const hours = Math.round(mins / 60);
  if (hours < 48) return `${hours} hour${hours > 1 ? "s" : ""} ago`;
  return date(iso.slice(0, 10));
}

export function News() {
  const [tab, setTab] = useState<Tab>("Latest News");
  const [chip, setChip] = useState("All");

  return (
    <>
      <div className="title-with-icon page-head">
        <div className="title-with-icon">
          <span className="hero-icon"><Newspaper size={28} /></span>
          <div>
            <h1 className="page-title">News &amp; Research</h1>
            <div className="page-sub">Latest market news, company announcements and PSX filings.</div>
          </div>
        </div>
      </div>
      <div className="grid row-news">
        <div style={{ minWidth: 0 }}>
          <div className="tabs-line" style={{ marginTop: 0 }}>
            {TABS.map((t) => <button key={t} className={t === tab ? "on" : ""} onClick={() => setTab(t)}>{t}</button>)}
          </div>
          {tab === "Latest News" && (
            <>
              <div className="filter-tabs">
                {CHIPS.map((c) => <button key={c} className={c === chip ? "on" : ""} onClick={() => setChip(c)}>{c}</button>)}
              </div>
              <NewsList category={chip === "All" ? undefined : chip} />
            </>
          )}
          {tab === "Company News" && <CompanyNews />}
          {tab === "Sectors News" && <NewsList category="Sectors" />}
          {tab === "Research Reports" && <Filings limit={40} big />}
        </div>
        <aside className="news-side">
          <section className="card">
            <div className="card-head"><h3>Research Reports</h3><span className="right small muted">PSX filings</span></div>
            <Filings limit={7} />
          </section>
          <AIInsight />
        </aside>
      </div>
    </>
  );
}

function NewsList({ category }: { category?: string }) {
  const news = useNews(category, 60);
  return (
    <Async query={news} height={500}>
      {({ items, sentiment_method }) => items.length === 0 ? (
        <div className="card empty">No articles in this category yet. News is fetched daily by <code>psx-daily</code> (or <code>psx-update-news</code>).</div>
      ) : (
        <>
          <div className="news-list">{items.map((n) => <NewsCard key={n.id} n={n} />)}</div>
          <div className="note">Sources: Dawn and Business Recorder RSS feeds. Sentiment: {sentiment_method}</div>
        </>
      )}
    </Async>
  );
}

function NewsCard({ n }: { n: NewsItem }) {
  return (
    <a className="card news-card" href={n.link} target="_blank" rel="noreferrer">
      {n.image ? <img src={n.image} alt="" loading="lazy" /> : <div className="news-img-ph"><Newspaper size={26} /></div>}
      <div style={{ minWidth: 0, flex: 1 }}>
        <div className="news-top">
          <span className={`cat-chip ${n.category.toLowerCase()}`}>{n.sector && n.category === "Sectors" ? n.sector : n.category}</span>
          {n.symbols.map((s) => <span key={s} className="cat-chip sym">{s}</span>)}
          <span className={`senti ${n.sentiment.toLowerCase()}`}>{n.sentiment}</span>
        </div>
        <h4>{n.title}</h4>
        <p className="small muted">{n.summary}</p>
        <div className="small muted news-meta"><span>{n.source}</span><span><Clock size={12} /> {timeAgo(n.published)}</span></div>
      </div>
    </a>
  );
}

function CompanyNews() {
  const ann = useAnnouncements(undefined, 60);
  return (
    <Async query={ann} height={500}>
      {(rows) => (
        <section className="card">
          <table>
            <thead><tr><th>Date</th><th>Company</th><th>Category</th><th>Announcement</th><th /></tr></thead>
            <tbody>
              {rows.map((a, i) => (
                <tr key={i}>
                  <td className="muted" style={{ whiteSpace: "nowrap" }}>{date(a.date)}</td>
                  <td><Link to={`/stocks/${a.symbol}`}><b>{a.symbol}</b></Link><div className="small muted">{a.company_name}</div></td>
                  <td className="small">{a.category}</td>
                  <td>{a.title}</td>
                  <td>{a.pdf_url && <a href={a.pdf_url} target="_blank" rel="noreferrer" title="Open PDF"><FileText size={16} /></a>}</td>
                </tr>
              ))}
            </tbody>
          </table>
          <div className="note">From PSX company pages (refreshed weekly by <code>psx-daily --retrain</code>).</div>
        </section>
      )}
    </Async>
  );
}

function Filings({ limit, big = false }: { limit: number; big?: boolean }) {
  const ann = useAnnouncements(undefined, 300);
  const rows = useMemo(
    () => (ann.data ?? []).filter((a) => a.category === "Financial Results" && a.pdf_url).slice(0, limit),
    [ann.data, limit],
  );
  return (
    <Async query={ann} height={big ? 500 : 300}>
      {() => (
        <div className={big ? "card filings big" : "filings"}>
          {rows.map((a) => <FilingRow key={`${a.symbol}-${a.date}-${a.title}`} a={a} />)}
          {rows.length === 0 && <div className="empty small">No financial results filed recently.</div>}
        </div>
      )}
    </Async>
  );
}

function FilingRow({ a }: { a: Announcement }) {
  return (
    <a className="filing" href={a.pdf_url ?? "#"} target="_blank" rel="noreferrer">
      <span className="pdf-badge">PDF</span>
      <div style={{ minWidth: 0, flex: 1 }}>
        <b>{a.symbol} · {a.company_name}</b>
        <div className="small muted filing-title">{a.title}</div>
        <div className="small muted">{date(a.date)}</div>
      </div>
      <Download size={16} className="muted" />
    </a>
  );
}

function AIInsight() {
  const preds = usePredictions(5);
  const sectors = useMemo(() => {
    const g = new Map<string, Array<{ symbol: string; score: number }>>();
    for (const p of preds.data?.items ?? []) {
      if (!p.sector || p.score == null) continue;
      g.set(p.sector, [...(g.get(p.sector) ?? []), { symbol: p.symbol, score: p.score }]);
    }
    return [...g.entries()]
      .filter(([, v]) => v.length >= 3)
      .map(([sector, v]) => ({ sector, avg: v.reduce((a, b) => a + b.score, 0) / v.length, top: [...v].sort((a, b) => b.score - a.score).slice(0, 3) }))
      .sort((a, b) => b.avg - a.avg)
      .slice(0, 2);
  }, [preds.data]);
  return (
    <section className="card ai-insight">
      <div className="card-head"><h3 style={{ display: "flex", gap: 8, alignItems: "center" }}><Lightbulb size={18} /> AI Research Insight</h3><span className="right small up">Powered by AI</span></div>
      <div className="small muted" style={{ marginBottom: 8 }}>Sectors to watch next week (highest average AI score, 3+ rated stocks)</div>
      {sectors.map((s) => (
        <div key={s.sector} className="insight-box">
          <div style={{ display: "flex", justifyContent: "space-between", gap: 8 }}>
            <b>{s.sector}</b><span className="cat-chip">Avg score {s.avg.toFixed(0)}</span>
          </div>
          <div className="small muted" style={{ margin: "6px 0" }}>Key stocks</div>
          <div style={{ display: "flex", gap: 6, flexWrap: "wrap" }}>
            {s.top.map((t) => <Link key={t.symbol} className="cat-chip sym" to={`/stocks/${t.symbol}`}>{t.symbol}</Link>)}
          </div>
        </div>
      ))}
      <Link className="btn-primary block" to="/prediction">View detailed analysis <ArrowRight size={14} /></Link>
    </section>
  );
}
