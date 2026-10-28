import { Clock, Star } from "lucide-react";
import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { useIndexHistory, useMovers, useOverview, usePredictions, useStock } from "../api/hooks";
import type { Quote, Range } from "../api/types";
import { AreaChart, Sparkline } from "../components/charts";
import { useProfile } from "../lib/stores";
import { Async, Card, Change, ProbabilityGauge, RANGES, Segmented, SignalBadge } from "../components/ui";
import { compact, date, price, signed, trendClass } from "../lib/format";
import { useWatchlist } from "../lib/storage";
import { PortfolioSummary } from "./Portfolio";

function greeting() {
  const h = new Date().getHours();
  return h < 12 ? "Good Morning" : h < 17 ? "Good Afternoon" : "Good Evening";
}

function StatCards() {
  const overview = useOverview();
  const spark = useIndexHistory("1M");
  return (
    <Async query={overview} height={92}>
      {(o) => (
        <div className="grid stats">
          <Card>
            <div className="stat-label" title={o.index.description}>{o.index.name}</div>
            <div style={{ display: "flex", alignItems: "end", justifyContent: "space-between" }}>
              <div>
                <div className="stat-value">{price(o.index.value)}</div>
                <div className={`stat-sub ${trendClass(o.index.change)}`}>
                  {signed(o.index.change)} (<Change value={o.index.change_pct} />)
                </div>
              </div>
              <Sparkline data={(spark.data ?? []).map((p) => p.value)} />
            </div>
          </Card>
          <MoverStat label="Top Gainer" q={o.top_gainer} />
          <MoverStat label="Top Loser" q={o.top_loser} />
          <Card>
            <div className="stat-label">Most Active</div>
            <div className="stat-value" style={{ color: "var(--accent)" }}>{compact(o.most_active?.volume)}</div>
            <div className="stat-sub muted">{o.most_active?.symbol} · shares traded</div>
          </Card>
          <Card>
            <div className="stat-label">Market Status</div>
            <div className={`stat-value ${o.market_status.is_open ? "up" : "down"}`}>
              {o.market_status.label}
            </div>
            <div className="stat-sub muted"><Clock size={11} /> {o.market_status.note}</div>
            <div className="stat-sub muted">Data as of {date(o.as_of)}</div>
          </Card>
        </div>
      )}
    </Async>
  );
}

function MoverStat({ label, q }: { label: string; q: Quote | null }) {
  return (
    <Card>
      <div className="stat-label">{label}</div>
      {q ? (
        <Link to={`/stocks/${q.symbol}`} style={{ color: "inherit" }}>
          <div className="stat-value">{q.symbol} <span className="small muted">{price(q.close)}</span></div>
          <div className="stat-sub"><Change value={q.change_pct} /> · by % change</div>
        </Link>
      ) : <div className="muted">–</div>}
    </Card>
  );
}

function IndexChart() {
  const [range, setRange] = useState<Range>("1Y");
  const history = useIndexHistory(range);
  return (
    <Card
      title="Market Index (Liquid-150)"
      right={<Segmented options={RANGES} value={range} onChange={setRange} />}
    >
      <Async query={history} height={260}>{(d) => <AreaChart data={d} />}</Async>
      <div className="note">
        Equal-weighted index of the 150 most liquid PSX stocks. KSE-100 will replace it once its
        data source is added.
      </div>
    </Card>
  );
}

function WatchlistRow({ symbol, onOpen }: { symbol: string; onOpen: () => void }) {
  const { data } = useStock(symbol);
  const { toggle } = useWatchlist();
  return (
    <tr className="clickable" onClick={onOpen}>
      <td>
        <b>{symbol}</b>
        <div className="small muted">{data?.company_name ?? ""}</div>
      </td>
      <td className="num">{price(data?.quote.close)}</td>
      <td className="num"><Change value={data?.quote.change_pct} /></td>
      <td className="num">
        <Star
          size={15} fill="currentColor" className="muted"
          onClick={(e) => { e.stopPropagation(); toggle(symbol); }}
        />
      </td>
    </tr>
  );
}

export function WatchlistTable() {
  const { symbols } = useWatchlist();
  const navigate = useNavigate();
  if (!symbols.length) {
    return <div className="empty">Your watchlist is empty. Add stocks with the ☆ on a stock page.</div>;
  }
  return (
    <table>
      <thead>
        <tr><th>Symbol</th><th className="num">Price</th><th className="num">Change</th><th /></tr>
      </thead>
      <tbody>
        {symbols.map((s) => <WatchlistRow key={s} symbol={s} onOpen={() => navigate(`/stocks/${s}`)} />)}
      </tbody>
    </table>
  );
}

function TopRecommendation() {
  const preds = usePredictions(5, "BUY");
  return (
    <Card title="AI Recommendations" right={<Link to="/recommendations">View All</Link>}>
      <Async query={preds} height={200}>
        {(p) => {
          const top = p.items[0];
          if (!top) return <div className="empty">No BUY signals today.</div>;
          return (
            <div className="grid cols-2" style={{ alignItems: "center" }}>
              <div>
                <Link to={`/stocks/${top.symbol}`} style={{ color: "inherit" }}>
                  <h3>{top.company_name}</h3>
                  <div className="small muted">{top.symbol} · {top.sector}</div>
                  <div className="stat-value">{price(top.close)} <span className="small muted">PKR</span></div>
                </Link>
                <table className="mt small">
                  <tbody>
                    {p.items.slice(1, 5).map((i) => (
                      <tr key={i.symbol}>
                        <td><Link to={`/stocks/${i.symbol}`}>{i.symbol}</Link></td>
                        <td className="num">{(i.prob * 100).toFixed(1)}%</td>
                        <td className="num"><SignalBadge signal={i.signal} /></td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
              <div>
                <ProbabilityGauge prob={top.prob} signal={top.signal} />
                <div className="note" style={{ textAlign: "center" }}>
                  Probability of beating the median liquid stock over the next 5 sessions.
                  Signals as of {date(p.as_of)}.
                </div>
              </div>
            </div>
          );
        }}
      </Async>
    </Card>
  );
}

function MoversTable({ title, rows, metric }: { title: string; rows: Quote[]; metric: "change" | "volume" }) {
  const navigate = useNavigate();
  return (
    <div>
      <div className="stat-label" style={{ marginBottom: 6 }}>{title}</div>
      <table>
        <tbody>
          {rows.map((q, i) => (
            <tr key={q.symbol} className="clickable" onClick={() => navigate(`/stocks/${q.symbol}`)}>
              <td className="muted">{i + 1}</td>
              <td><b>{q.symbol}</b></td>
              <td className="num">{price(q.close)}</td>
              <td className="num">
                {metric === "change" ? <Change value={q.change_pct} /> : <span style={{ color: "var(--accent)" }}>{compact(q.volume)}</span>}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

export function MarketMovers() {
  const movers = useMovers(5);
  return (
    <Card title="Market Movers">
      <Async query={movers} height={180}>
        {(m) => (
          <div className="grid cols-3">
            <MoversTable title="Top Gainers" rows={m.gainers} metric="change" />
            <MoversTable title="Top Losers" rows={m.losers} metric="change" />
            <MoversTable title="Most Active (Volume)" rows={m.active} metric="volume" />
          </div>
        )}
      </Async>
      <div className="note">Gainers and losers exclude stocks with fewer than 10,000 shares traded.</div>
    </Card>
  );
}

export function Dashboard() {
  const firstName = useProfile().name.split(" ")[0];
  return (
    <>
      <h1 className="page-title">{greeting()}, {firstName}! 👋</h1>
      <div className="page-sub">Here's what's happening in the market.</div>
      <StatCards />
      <div className="grid row-2 mt">
        <IndexChart />
        <Card title="My Watchlist" right={<Link to="/watchlist">View All</Link>}>
          <WatchlistTable />
        </Card>
      </div>
      <div className="grid row-3 mt">
        <TopRecommendation />
        <Card title="Market News">
          <div className="empty">News &amp; sentiment analysis arrives in Phase 5 (NLP).</div>
        </Card>
        <Card title="My Virtual Portfolio" right={<Link to="/portfolio">View All</Link>}>
          <PortfolioSummary />
        </Card>
      </div>
      <div className="mt"><MarketMovers /></div>
    </>
  );
}
