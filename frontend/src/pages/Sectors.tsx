import { useState } from "react";
import { Link } from "react-router-dom";
import { useSectors } from "../api/hooks";
import type { SectorRow } from "../api/types";
import { SignedBarChart } from "../components/charts";
import { Async, Card, Change, Segmented } from "../components/ui";
import { compact, date, pct } from "../lib/format";

type Period = "change_pct" | "ret_1w" | "ret_1m" | "ret_3m" | "ret_ytd";
const PERIODS: Record<Period, string> = { change_pct: "1D", ret_1w: "1W", ret_1m: "1M", ret_3m: "3M", ret_ytd: "YTD" };

export function Sectors() {
  const sectors = useSectors();
  const [period, setPeriod] = useState<Period>("ret_1m");

  return (
    <>
      <h1 className="page-title">Sectors Performance</h1>
      <div className="page-sub">
        Return of the median stock in each sector (stocks that traded in the last 20 sessions),
        so one speculative rally cannot dominate a sector. Sectors are ordered by value traded.
      </div>
      <Async query={sectors} height={500}>
        {({ as_of, items }) => {
          const chart = items
            .filter((s) => s[period] != null)
            .map((s) => ({ label: s.sector, value: s[period] as number }))
            .sort((a, b) => b.value - a.value);
          return (
            <>
              <Card
                title={`Sector returns (${PERIODS[period]})`}
                right={<Segmented options={Object.keys(PERIODS) as Period[]} value={period} onChange={setPeriod} format={(p) => PERIODS[p]} />}
              >
                <SignedBarChart data={chart} format={(v) => pct(v, 1)} />
              </Card>
              <Card className="mt" title="All sectors" right={<span className="small muted">as of {date(as_of)}</span>}>
                <div style={{ overflowX: "auto" }}><SectorTable items={items} /></div>
              </Card>
            </>
          );
        }}
      </Async>
    </>
  );
}

function SectorTable({ items }: { items: SectorRow[] }) {
  return (
    <table>
      <thead>
        <tr>
          <th>Sector</th><th className="num">Stocks</th><th className="num">Adv / Dec</th>
          <th className="num">Value traded</th>
          {Object.values(PERIODS).map((p) => <th key={p} className="num">{p}</th>)}
          <th>Best today</th><th>Worst today</th>
        </tr>
      </thead>
      <tbody>
        {items.map((s) => (
          <tr key={s.sector}>
            <td><b>{s.sector}</b></td>
            <td className="num">{s.stocks}</td>
            <td className="num"><span className="up">{s.advancers}</span> / <span className="down">{s.decliners}</span></td>
            <td className="num">{compact(s.traded_value)}</td>
            {(Object.keys(PERIODS) as Period[]).map((p) => <td key={p} className="num"><Change value={s[p]} digits={1} /></td>)}
            <td>{s.best_symbol && <><Link to={`/stocks/${s.best_symbol}`}>{s.best_symbol}</Link> <Change value={s.best_change} digits={1} /></>}</td>
            <td>{s.worst_symbol && <><Link to={`/stocks/${s.worst_symbol}`}>{s.worst_symbol}</Link> <Change value={s.worst_change} digits={1} /></>}</td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}
