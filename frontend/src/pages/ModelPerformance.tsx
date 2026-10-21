import { useState } from "react";
import { useModelPerformance } from "../api/hooks";
import type { ModelPerformance as Perf } from "../api/types";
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
                ? "The ensemble averages LightGBM and LSTM. See the LightGBM tab for which features matter most."
                : "Deep learning models learn from 60-session sequences of all features together, so there is no simple per-feature importance like LightGBM's."}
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
        earlier years. Live signals come from the ensemble (50/50 LightGBM + LSTM); the other
        models are shown for comparison.
      </div>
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
              {m ? <HorizonView m={m} /> : <div className="empty">No trained model found. Run psx-train.</div>}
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
