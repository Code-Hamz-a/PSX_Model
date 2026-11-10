import type { LucideIcon } from "lucide-react";
import {
  ArrowRight, BookOpen, Bot, BrainCircuit, Briefcase, ChartLine, ChevronDown, CircleHelp, FileText, GraduationCap,
  MessageSquare, Search, ShieldCheck, ThumbsUp, Wrench,
} from "lucide-react";
import { type ReactNode, useMemo, useState } from "react";
import { Link } from "react-router-dom";
import { useStoredState } from "../lib/storage";
import { PageHeader } from "./Settings";

interface Article { q: string; a: string; link?: [string, string] }
interface Category { name: string; sub: string; icon: LucideIcon; articles: Article[] }

const CATEGORIES: Category[] = [
  {
    name: "Getting Started", sub: "Learn the basics of StockNova", icon: GraduationCap, articles: [
      { q: "What is StockNova?", a: "StockNova is a research dashboard for the Pakistan Stock Exchange. It downloads PSX's daily market data, trains Nova, its AI model, on it, and shows the results: AI recommendations, market overview, sectors, technical analysis, a virtual portfolio and an AI chatbot.", link: ["/", "Open the Dashboard"] },
      { q: "How fresh is the data?", a: "PSX publishes each day's prices after the market closes. StockNova then updates its prices, predictions and news once a day. Every page shows the date of the data it uses. There are no live (intraday) prices." },
      { q: "Where is my data saved?", a: "Your watchlist, alerts, virtual portfolio, chat history and settings are saved in this browser only. Settings > Data & Privacy lets you export or delete them.", link: ["/settings", "Open Settings"] },
    ],
  },
  {
    name: "Market & Data", sub: "Market data, indexes and indicators", icon: ChartLine, articles: [
      { q: "Where do prices come from?", a: "From the PSX Data Portal's daily market summary files (all listed companies, 2014 onward). Prices are adjusted for dividends, bonus shares and rights so that returns and charts are not distorted by corporate actions." },
      { q: "How are the KSE-100 and other indices shown?", a: "Official index values come from the PSX indices page and are stored every day. Older history is reconstructed from today's constituents and is approximate; charts say so.", link: ["/market", "Open Market Overview"] },
      { q: "How is a sector's performance calculated?", a: "As the median return of the sector's actively traded stocks, so one stock with a huge move cannot dominate the sector. Market cap uses share counts from PSX company pages.", link: ["/sectors", "Open Sectors Performance"] },
    ],
  },
  {
    name: "AI Features", sub: "How our AI models work", icon: BrainCircuit, articles: [
      { q: "Understanding AI recommendations", a: "Each day the models rank the 150 most liquid PSX stocks by their chance of beating the median stock over the next week (5 sessions) or month (20 sessions). The top 20% are BUY, the bottom 20% SELL and the rest HOLD.", link: ["/recommendations", "Open AI Recommendation"] },
      { q: "What do recommendation scores mean?", a: "The AI score (0-100) is the stock's rank among the 150 stocks: 100 is the best-ranked. 'Hist. return' and targets are the average past return of stocks in the same score band in historical tests, not a promise. Even the best band beats the market only a little more than half the time." },
      { q: "How accurate are the models?", a: "Model Performance shows the out-of-sample results year by year (AUC, hit rate, backtest after trading costs). Stock prediction is hard: the edge is small but measurable.", link: ["/model", "Open Model Performance"] },
      { q: "What can the AI chatbot answer?", a: "Top picks, stocks to avoid, how the market did, top gainers and losers, sector summaries and any listed company, in English or Roman Urdu. It answers from StockNova's own data.", link: ["/chat", "Open AI Chatbot"] },
    ],
  },
  {
    name: "Portfolio & Tools", sub: "Virtual portfolio, watchlist and alerts", icon: Briefcase, articles: [
      { q: "How does the Virtual Portfolio work?", a: "You start with PKR 1,000,000 of virtual cash and buy or sell at the latest closing price, with a 0.15% fee per trade. It is paper trading for practice; no real orders are placed.", link: ["/portfolio", "Open Portfolio"] },
      { q: "How to create and manage your watchlist", a: "Use 'Add Stock' on the Watchlist page or the star on any stock page. Star a stock in the watchlist to add it to Favourites.", link: ["/watchlist", "Open Watchlist"] },
      { q: "How to set price alerts for a stock", a: "Alerts & Notifications > Create New Alert: choose a stock, a condition (price above/below, % change, volume surge, RSI) and a value. Alerts are checked against each day's closing data.", link: ["/alerts", "Open Alerts"] },
    ],
  },
  {
    name: "Account & Security", sub: "Your profile and privacy", icon: ShieldCheck, articles: [
      { q: "How to change your name or profile details", a: "Open your profile from the menu at the top right and choose Edit Profile. The name is used in the header and greetings.", link: ["/profile", "Open Profile"] },
      { q: "How to change your notification settings", a: "Settings > Notification Preferences turns price alerts, AI signals and news notifications on or off.", link: ["/settings", "Open Settings"] },
    ],
  },
  {
    name: "Troubleshooting", sub: "Common issues and fixes", icon: Wrench, articles: [
      { q: "A page says it couldn't be loaded", a: "Press 'Try again' or refresh the page after a moment. If it keeps happening, please send us a note through Feedback below." },
      { q: "Prices or predictions look old", a: "Prices update once a day, after PSX publishes the closing data, so during market hours you see the previous session. Every page shows the date of its data. Some monthly and yearly forecasts appear only once their models are ready." },
      { q: "News is empty", a: "News updates once a day from Dawn and Business Recorder. If a category is empty, it has no recent articles; please check again later." },
    ],
  },
];

const POPULAR = [
  "How to create and manage your watchlist", "Understanding AI recommendations", "How does the Virtual Portfolio work?",
  "How to set price alerts for a stock", "What do recommendation scores mean?", "How to change your notification settings",
];

const GUIDES: Array<[string, string, string, LucideIcon]> = [
  ["/", "Getting started with StockNova", "Dashboard, search and navigation", BookOpen],
  ["/recommendations", "Understanding AI recommendations", "Scores, labels and targets", BrainCircuit],
  ["/portfolio", "Managing your virtual portfolio", "Buy, sell and track performance", Briefcase],
];

export function Help() {
  const [query, setQuery] = useState("");
  const [category, setCategory] = useState<string | null>(null);
  const [open, setOpen] = useState<string | null>(null);
  const all = useMemo(() => CATEGORIES.flatMap((c) => c.articles.map((a) => ({ ...a, category: c.name }))), []);
  const q = query.trim().toLowerCase();
  const results = q ? all.filter((a) => `${a.q} ${a.a}`.toLowerCase().includes(q))
    : category ? all.filter((a) => a.category === category) : null;
  const show = (title: string) => { setOpen(title); setQuery(""); setCategory(null); document.getElementById("help-articles")?.scrollIntoView({ behavior: "smooth" }); };

  return (
    <>
      <PageHeader icon={CircleHelp} title="Help & Support" sub="We are here to help you with anything related to StockNova" />
      <section className="card help-search">
        <h3>How can we help you?</h3>
        <div className="help-search-row">
          <Search size={16} />
          <input value={query} onChange={(e) => { setQuery(e.target.value); setCategory(null); }} placeholder="Search for help articles, topics or questions..." />
        </div>
      </section>

      {results && (
        <section className="card mt" id="help-results">
          <div className="card-head"><h3>{q ? `Results for "${query}"` : category}</h3><button className="right link-btn" onClick={() => { setQuery(""); setCategory(null); }}>Clear</button></div>
          {results.length === 0 ? <div className="empty small">No articles match. Try the AI chatbot for questions about stocks.</div>
            : results.map((a) => <ArticleRow key={a.q} a={a} open={open === a.q} toggle={() => setOpen(open === a.q ? null : a.q)} />)}
        </section>
      )}

      <section className="card mt">
        <h3 style={{ marginTop: 0 }}>Browse by Category</h3>
        <div className="help-cats">
          {CATEGORIES.map(({ name, sub, icon: Icon, articles }) => (
            <button key={name} className="help-cat" onClick={() => { setCategory(name); setQuery(""); }}>
              <span className="help-cat-icon"><Icon size={26} /></span>
              <b>{name}</b>
              <span className="small muted">{sub}</span>
              <span className="small up">{articles.length} articles <ArrowRight size={12} /></span>
            </button>
          ))}
        </div>
      </section>

      <div className="grid row-2-equal mt" id="help-articles">
        <section className="card">
          <h3 style={{ marginTop: 0 }}>Popular Articles</h3>
          {POPULAR.map((t) => {
            const a = all.find((x) => x.q === t)!;
            return <ArticleRow key={t} a={a} open={open === t} toggle={() => setOpen(open === t ? null : t)} />;
          })}
        </section>
        <section className="card">
          <h3 style={{ marginTop: 0 }}>Quick Guides</h3>
          <div className="guides">
            {GUIDES.map(([to, title, sub, Icon]) => (
              <Link key={to} to={to} className="guide">
                <span className="guide-thumb"><span className="small">STOCK<b>NOVA</b></span><Icon size={30} /></span>
                <b className="small">{title}</b>
                <span className="small muted">{sub}</span>
              </Link>
            ))}
          </div>
          <div className="small muted" style={{ marginTop: 10 }}>Or read: <a href="#" onClick={(e) => { e.preventDefault(); show("What is StockNova?"); }}>What is StockNova?</a></div>
        </section>
      </div>

      <section className="card mt">
        <h3 style={{ margin: 0 }}>Still Need Help?</h3>
        <div className="small muted" style={{ marginBottom: 14 }}>Ask the AI assistant or send us your feedback</div>
        <div className="grid support-grid">
          <SupportCard icon={Bot} title="Live Chat" sub="Ask Nova about stocks, sectors and the market." action={<Link className="btn-outline block" to="/chat">Start Chat</Link>} foot="Available 24/7 · answers from our data" />
          <SupportCard icon={FileText} title="Documentation" sub="Every page and model is explained in the articles above." action={<button className="btn-outline block" onClick={() => setCategory("Getting Started")}>Browse Articles</button>} foot={`${all.length} articles`} />
          <Feedback />
        </div>
      </section>
    </>
  );
}

function ArticleRow({ a, open, toggle }: { a: Article & { category: string }; open: boolean; toggle: () => void }) {
  return (
    <div className={`article${open ? " open" : ""}`}>
      <button onClick={toggle}><FileText size={15} className="up" /><span>{a.q}</span><ChevronDown size={16} /></button>
      {open && (
        <div className="article-body small">
          <p>{a.a}</p>
          {a.link && <Link to={a.link[0]}>{a.link[1]} <ArrowRight size={12} /></Link>}
        </div>
      )}
    </div>
  );
}

function SupportCard({ icon: Icon, title, sub, action, foot }: { icon: LucideIcon; title: string; sub: string; action: ReactNode; foot: string }) {
  return (
    <div className="support-card">
      <div className="support-head"><span className="help-cat-icon"><Icon size={22} /></span><b>{title}</b></div>
      <div className="small muted">{sub}</div>
      {action}
      <div className="small muted center">{foot}</div>
    </div>
  );
}

function Feedback() {
  const [saved, setSaved] = useStoredState<Array<{ at: string; text: string; rating: number }>>("stocknova.feedback", []);
  const [text, setText] = useState("");
  const [sent, setSent] = useState(false);
  return (
    <div className="support-card">
      <div className="support-head"><span className="help-cat-icon"><ThumbsUp size={22} /></span><b>Feedback</b></div>
      {sent ? <div className="small up">Thank you! Saved ({saved.length} in this browser; included in Settings &gt; Export My Data).</div> : (
        <textarea className="input" rows={2} value={text} onChange={(e) => setText(e.target.value)} placeholder="Share your feedback to help us improve" />
      )}
      <button className="btn-outline block" disabled={!sent && !text.trim()} onClick={() => {
        if (sent) { setSent(false); return; }
        setSaved([...saved, { at: new Date().toISOString(), text: text.trim(), rating: 0 }]);
        setText(""); setSent(true);
      }}><MessageSquare size={14} /> {sent ? "Write another" : "Give Feedback"}</button>
      <div className="small muted center">Saved locally</div>
    </div>
  );
}
