import { useState } from "react";
import { useLiveTrackRecord, useModelPerformance } from "../api/hooks";
import type { LiveTrackRecord, ModelPerformance as Perf } from "../api/types";
import { EquityChart, ImportanceChart } from "../components/charts";
import { Async, Card, Segmented } from "../components/ui";
import { pct } from "../lib/format";

const f4 = (v: unknown) => (typeof v === "number" ? v.toFixed(4) : String(v ?? "–"));

function Stat({ label, value, sub }: { label: string; value: string; sub?: string }) {
  return (
    <Card>
      <div className="stat-label">{label}</div>
      <div className="stat-value">{value}</div>
      {sub && <div className="stat-sub muted">{sub}</div>}
    </Card>
  );
}

function HorizonView({ m }: { m: Perf }) {
  const s = m.backtest_summary.strategy, b = m.backtest_summary.benchmark;
  return (
    <>
      <div className="grid stats">
        <Stat label="AUC (out-of-sample)" value={m.overall.auc.toFixed(3)} sub="0.500 = coin flip" />
        <Stat label="Top-10% hit rate" value={pct(m.overall.top_decile_hit_rate, 1, false)} sub="picks that beat the median (base 50%)" />
        <Stat label="Rank IC" value={m.overall.rank_ic.toFixed(3)} sub="avg daily Spearman correlation" />
        <Stat label="Backtest CAGR" value={pct(s.cagr, 1, false)} sub={`benchmark ${pct(b.cagr, 1, false)}`} />
        <Stat label="Max drawdown" value={pct(s.max_drawdown, 1, false)} sub={`benchmark ${pct(b.max_drawdown, 1, false)}`} />
      </div>

      <div className="grid row-2 mt">
        <Card title="Walk-forward backtest (out-of-sample)">
          <EquityChart data={m.equity_curve} />
          <div className="note">
            Every {m.horizon} sessions: buy the model's top 10 stocks, equal weight, 0.2% cost per
            side. Fills at the official close are assumed; taxes and market impact are not modelled.
          </div>
        </Card>
        <Card title="What the model looks at">
          {m.feature_importance.length ? (
            <ImportanceChart data={m.feature_importance.slice(0, 12)} />
          ) : (
            <div className="empty">
              {m.model === "ensemble"
                ? "Nova AI averages Model A and Model B. See the Model A tab for which features matter most."
                : "This model learns from 60-session sequences of all features together, so there is no simple per-feature importance like Model A's."}
            </div>
          )}
        </Card>
      </div>

      <Card className="mt" title="Results by test year">
        <table>
          <thead>
            <tr>
              <th>Test year</th><th>Trained up to</th><th className="num">Train rows</th>
              <th className="num">AUC</th><th className="num">Accuracy</th><th className="num">Top-10% hit</th>
              <th className="num">Rank IC</th>
            </tr>
          </thead>
          <tbody>
            {m.folds.map((fo) => (
              <tr key={String(fo.test_year)}>
                <td>{fo.test_year}</td>
                <td className="muted">{String(fo.train_end).slice(0, 10)}</td>
                <td className="num">{Number(fo.train_rows).toLocaleString()}</td>
                <td className="num">{f4(fo.auc)}</td>
                <td className="num">{f4(fo.accuracy)}</td>
                <td className="num">{f4(fo.top_decile_hit_rate)}</td>
                <td className="num">{f4(fo.rank_ic)}</td>
              </tr>
            ))}
          </tbody>
        </table>
        <div className="note">
          Final model trained on {m.train_rows.toLocaleString()} rows ({m.train_start} to {m.train_end}),
          at {m.trained_at.replace("T", " ")}.
        </div>
      </Card>
    </>
  );
}

export function ModelPerformance() {
  const perf = useModelPerformance();
  const [model, setModel] = useState<string | null>(null);
  const [horizon, setHorizon] = useState<number | null>(null);
  return (
    <>
      <h1 className="page-title">Model Performance</h1>
      <div className="page-sub">
        Every number below is out-of-sample: each year is predicted by a model trained only on
        earlier years. Live signals come from Nova AI (50/50 Model A + Model B); the other
        models are shown for comparison.
      </div>
      <LiveSection />
      <Async query={perf} height={400}>
        {(list) => {
          const models = [...new Map(list.map((x) => [x.model, x.model_label])).entries()];
          const mdl = model ?? models[0]?.[0];
          const forModel = list.filter((x) => x.model === mdl);
          const h = forModel.some((x) => x.horizon === horizon) ? horizon! : forModel[0]?.horizon;
          const m = forModel.find((x) => x.horizon === h);
          return (
            <>
              <div style={{ marginBottom: 14, display: "flex", gap: 12, flexWrap: "wrap" }}>
                {models.length > 1 && (
                  <Segmented options={models.map(([id]) => id)} value={mdl} onChange={setModel}
                    format={(id) => models.find(([k]) => k === id)?.[1] ?? id} />
                )}
                <Segmented options={forModel.map((x) => x.horizon)} value={h} onChange={setHorizon}
                  format={(v) => `${v}-session horizon`} />
              </div>
              {models.length > 1 && <div style={{ marginBottom: 16 }}><ComparisonTable list={list} horizon={h} /></div>}
              {m ? <HorizonView m={m} /> : <div className="empty">Results for this model aren't available yet.</div>}
            </>
          );
        }}
      </Async>
    </>
  );
}

function years(x: Perf) {
  const ys = x.folds.map((f) => Number(f.test_year)).sort();
  return ys.length ? (ys[0] === ys[ys.length - 1] ? `${ys[0]}` : `${ys[0]}–${ys[ys.length - 1]}`) : "–";
}

function ComparisonTable({ list, horizon }: { list: Perf[]; horizon: number }) {
  const rows = list.filter((x) => x.horizon === horizon);
  return (
    <Card title={`All models, ${horizon}-session horizon`} className="" right={<span className="small muted">higher is better, except drawdown</span>}>
      <table>
        <thead>
          <tr>
            <th>Model</th><th>Test years</th><th className="num">AUC</th><th className="num">Rank IC</th>
            <th className="num">Top-10% hit</th><th className="num">Backtest CAGR</th><th className="num">Max drawdown</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((x) => (
            <tr key={x.model}>
              <td><b>{x.model_label}</b></td>
              <td className="muted">{years(x)}</td>
              <td className="num">{x.overall.auc.toFixed(4)}</td>
              <td className="num">{x.overall.rank_ic.toFixed(4)}</td>
              <td className="num">{pct(x.overall.top_decile_hit_rate, 1, false)}</td>
              <td className="num">{pct(x.backtest_summary.strategy.cagr, 1, false)}</td>
              <td className="num">{pct(x.backtest_summary.strategy.max_drawdown, 1, false)}</td>
            </tr>
          ))}
        </tbody>
      </table>
      <div className="note">Compare only models tested on the same years. Small AUC differences (under ~0.005) are within noise.</div>
    </Card>
  );
}

const share = (v: number | undefined) => (v == null ? "–" : pct(v, 1, false));

function LiveSection() {
  const live = useLiveTrackRecord();
  if (!live.data) return null; // not built yet: the rest of the page still works
  return (
    <div className="grid row-2" style={{ marginBottom: 16 }}>
      <LiveTable r={live.data} />
      <DataStatus r={live.data} />
    </div>
  );
}

function LiveTable({ r }: { r: LiveTrackRecord }) {
  const min = r.rules.min_sessions;
  return (
    <Card title="Live track record" right={<span className="small muted">since {r.horizons[0]?.first_session ?? "–"}</span>}>
      <table>
        <thead>
          <tr>
            <th>Horizon</th><th className="num">Days with result</th><th className="num">Live AUC</th>
            <th className="num">Past years AUC</th><th className="num">BUY beat median</th>
            <th className="num">SELL beat median</th><th>Status</th>
          </tr>
        </thead>
        <tbody>
          {r.horizons.map((h) => (
            <tr key={h.horizon}>
              <td>{h.horizon}-session</td>
              <td className="num">{h.matured_sessions} of {h.saved_sessions}</td>
              <td className="num">{h.auc == null ? "–" : h.auc.toFixed(3)}</td>
              <td className="num">{h.backtest_auc == null ? "–" : h.backtest_auc.toFixed(3)}</td>
              <td className="num">{share(h.buy_hit)}</td>
              <td className="num">{share(h.sell_hit)}</td>
              <td>
                {h.status === "ok"
                  ? <span className="tone-badge info">Enough days</span>
                  : <span className="tone-badge warn">Too early ({h.matured_sessions} of {min} days)</span>}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
      <div className="note">
        Each day's predictions are saved before the outcome is known, then checked against what
        actually happened. This is the one test the AI model cannot have seen during training.
        BUY picks should beat the median more than 50% of the time and SELL picks less. Until a
        horizon has {min} days with a result, a few good or bad days can move these numbers a lot.
        {r.missing_sessions.length > 0 && (
          <> No prediction was saved on {r.missing_sessions.length} trading day{r.missing_sessions.length > 1 ? "s" : ""} ({r.missing_sessions.join(", ")}); those days stay empty and are never filled in afterwards.</>
        )}
      </div>
    </Card>
  );
}

function DataStatus({ r }: { r: LiveTrackRecord }) {
  return (
    <Card title="Data status">
      <table>
        <thead>
          <tr><th>Source</th><th>Latest</th><th>Status</th></tr>
        </thead>
        <tbody>
          {r.freshness.map((f) => (
            <tr key={f.source}>
              <td>{f.label}</td>
              <td className="muted">{f.latest ?? "–"}</td>
              <td>{f.ok ? <span className="tone-badge up">Up to date</span> : <span className="tone-badge warn">Update needed</span>}</td>
            </tr>
          ))}
        </tbody>
      </table>
      <div className="note">Checked after every daily update, {r.generated.replace("T", " ").slice(0, 16)}.</div>
    </Card>
  );
}
