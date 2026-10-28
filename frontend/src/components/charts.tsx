import {
  AreaSeries, CandlestickSeries, ColorType, HistogramSeries, LineSeries, LineStyle, createChart,
  type IChartApi, type Time,
} from "lightweight-charts";
import { useEffect, useRef, useState } from "react";
import {
  Bar, BarChart, CartesianGrid, Cell, Legend, Line, LineChart, ResponsiveContainer, Tooltip, Treemap,
  XAxis, YAxis, type TreemapNode,
} from "recharts";
import type { Candle, SeriesPoint } from "../api/types";

/** Current theme colours from CSS variables; updates when the theme toggles. */
function useColors() {
  const read = () => {
    const s = getComputedStyle(document.documentElement);
    const v = (n: string) => s.getPropertyValue(n).trim();
    return { text: v("--muted"), border: v("--border"), up: v("--up"), down: v("--down"), accent: v("--accent") };
  };
  const [colors, setColors] = useState(read);
  useEffect(() => {
    const obs = new MutationObserver(() => setColors(read()));
    obs.observe(document.documentElement, { attributes: true, attributeFilter: ["data-theme"] });
    return () => obs.disconnect();
  }, []);
  return colors;
}

function useChart(height: number, build: (chart: IChartApi) => void, deps: unknown[]) {
  const ref = useRef<HTMLDivElement>(null);
  const c = useColors();
  useEffect(() => {
    if (!ref.current) return;
    // autoSize follows the container, so the container must not size itself from the
    // chart: a fixed height (and hidden overflow) prevents an endless grow-resize loop.
    ref.current.style.height = `${height}px`;
    ref.current.style.overflow = "hidden";
    ref.current.style.position = "relative";
    const chart = createChart(ref.current, {
      height,
      autoSize: true,
      layout: { background: { type: ColorType.Solid, color: "transparent" }, textColor: c.text, fontFamily: "Inter" },
      grid: { vertLines: { color: c.border }, horzLines: { color: c.border } },
      rightPriceScale: { borderColor: c.border },
      timeScale: { borderColor: c.border },
      crosshair: { mode: 0 },
    });
    build(chart);
    chart.timeScale().fitContent();
    return () => chart.remove();
  }, [height, c, ...deps]);
  return { ref, colors: c };
}

export function CandleChart({ data, height = 380 }: { data: Candle[]; height?: number }) {
  const colorsRef = useColors();
  const { ref } = useChart(height, (chart) => {
    const candles = chart.addSeries(CandlestickSeries, {
      upColor: colorsRef.up, downColor: colorsRef.down, borderVisible: false,
      wickUpColor: colorsRef.up, wickDownColor: colorsRef.down,
    });
    candles.setData(
      data.map((d) => ({
        time: d.date as Time,
        open: d.open ?? d.close, high: d.high ?? d.close, low: d.low ?? d.close, close: d.close,
      })),
    );
    const volume = chart.addSeries(HistogramSeries, { priceScaleId: "vol", priceFormat: { type: "volume" } });
    chart.priceScale("vol").applyOptions({ scaleMargins: { top: 0.8, bottom: 0 } });
    candles.priceScale().applyOptions({ scaleMargins: { top: 0.05, bottom: 0.25 } });
    volume.setData(
      data.map((d) => ({
        time: d.date as Time,
        value: d.volume,
        color: (d.close >= (d.open ?? d.close) ? colorsRef.up : colorsRef.down) + "66",
      })),
    );
  }, [data]);
  return <div ref={ref} />;
}

export function AreaChart({ data, height = 260, precision = 2 }: { data: SeriesPoint[]; height?: number; precision?: number }) {
  const c = useColors();
  const rising = data.length > 1 && data[data.length - 1].value >= data[0].value;
  const line = rising ? c.up : c.down;
  const { ref } = useChart(height, (chart) => {
    const s = chart.addSeries(AreaSeries, {
      lineColor: line, topColor: line + "55", bottomColor: line + "05", lineWidth: 2,
      priceFormat: { type: "price", precision, minMove: 1 / 10 ** precision },
    });
    s.setData(data.map((d) => ({ time: d.date as Time, value: d.value })));
  }, [data, line, precision]);
  return <div ref={ref} />;
}

export function Sparkline({ data, width = 90, height = 34 }: { data: number[]; width?: number; height?: number }) {
  if (data.length < 2) return null;
  const min = Math.min(...data), max = Math.max(...data);
  const pts = data
    .map((v, i) => `${(i / (data.length - 1)) * width},${height - ((v - min) / (max - min || 1)) * height}`)
    .join(" ");
  const color = data[data.length - 1] >= data[0] ? "var(--up)" : "var(--down)";
  return (
    <svg width={width} height={height}>
      <polyline points={pts} fill="none" stroke={color} strokeWidth="2" />
    </svg>
  );
}

const axis = { fill: "var(--muted)", fontSize: 11 };
const tooltipStyle = {
  contentStyle: { background: "var(--panel)", border: "1px solid var(--border)", borderRadius: 8 },
  labelStyle: { color: "var(--text)" },
};

export function EquityChart({ data }: { data: Array<{ date: string; strategy: number; benchmark: number }> }) {
  return (
    <ResponsiveContainer width="100%" height={300}>
      <LineChart data={data} margin={{ top: 8, right: 12, left: 0, bottom: 0 }}>
        <CartesianGrid stroke="var(--border)" vertical={false} />
        <XAxis dataKey="date" tick={axis} tickFormatter={(d: string) => d.slice(0, 7)} minTickGap={50} />
        <YAxis tick={axis} scale="log" domain={["auto", "auto"]} tickFormatter={(v: number) => `${v.toFixed(1)}x`} width={48} />
        <Tooltip {...tooltipStyle} formatter={(v) => `${Number(v).toFixed(2)}x`} labelFormatter={(d) => String(d).slice(0, 10)} />
        <Legend />
        <Line isAnimationActive={false} dataKey="strategy" name="Model top picks (after costs)" stroke="var(--accent)" dot={false} strokeWidth={2} />
        <Line isAnimationActive={false} dataKey="benchmark" name="Equal-weight universe" stroke="var(--warn)" dot={false} strokeWidth={2} />
      </LineChart>
    </ResponsiveContainer>
  );
}

export function ImportanceChart({ data }: { data: Array<{ feature: string; gain: number }> }) {
  return (
    <ResponsiveContainer width="100%" height={Math.max(220, data.length * 24)}>
      <BarChart data={data} layout="vertical" margin={{ left: 40, right: 16 }}>
        <XAxis type="number" tick={axis} tickFormatter={(v: number) => `${(v * 100).toFixed(0)}%`} />
        <YAxis type="category" dataKey="feature" tick={axis} width={140} />
        <Tooltip {...tooltipStyle} formatter={(v) => `${(Number(v) * 100).toFixed(1)}%`} />
        <Bar isAnimationActive={false} dataKey="gain" name="Share of gain" fill="var(--accent)" radius={[0, 4, 4, 0]} />
      </BarChart>
    </ResponsiveContainer>
  );
}

/** Horizontal bars coloured green/red by sign. */
export function SignedBarChart({ data, format, rowHeight = 22, labelWidth = 200 }: {
  data: Array<{ label: string; value: number }>;
  format: (v: number) => string;
  rowHeight?: number;
  labelWidth?: number;
}) {
  return (
    <ResponsiveContainer width="100%" height={Math.max(240, data.length * rowHeight + 30)}>
      <BarChart data={data} layout="vertical" margin={{ left: 10, right: 16 }}>
        <CartesianGrid stroke="var(--border)" horizontal={false} />
        <XAxis type="number" tick={axis} tickFormatter={format} />
        <YAxis type="category" dataKey="label" tick={axis} width={labelWidth} interval={0} />
        <Tooltip {...tooltipStyle} formatter={(v) => format(Number(v))} />
        <Bar isAnimationActive={false} dataKey="value" name="Return" radius={[0, 4, 4, 0]}>
          {data.map((d) => <Cell key={d.label} fill={d.value >= 0 ? "var(--up)" : "var(--down)"} />)}
        </Bar>
      </BarChart>
    </ResponsiveContainer>
  );
}

/** Daily advancing vs declining stocks. */
export function BreadthChart({ data }: { data: Array<{ date: string; advancers: number; decliners: number }> }) {
  const rows = data.map((d) => ({ ...d, decliners: -d.decliners }));
  return (
    <ResponsiveContainer width="100%" height={240}>
      <BarChart data={rows} stackOffset="sign" margin={{ top: 8, right: 12, left: 0, bottom: 0 }}>
        <CartesianGrid stroke="var(--border)" vertical={false} />
        <XAxis dataKey="date" tick={axis} tickFormatter={(d: string) => d.slice(5)} minTickGap={30} />
        <YAxis tick={axis} width={40} tickFormatter={(v: number) => String(Math.abs(v))} />
        <Tooltip {...tooltipStyle} formatter={(v) => Math.abs(Number(v))} />
        <Bar isAnimationActive={false} dataKey="advancers" name="Advancers" stackId="b" fill="var(--up)" />
        <Bar isAnimationActive={false} dataKey="decliners" name="Decliners" stackId="b" fill="var(--down)" />
      </BarChart>
    </ResponsiveContainer>
  );
}

export interface HeatCell {
  name: string;
  size: number;
  change: number | null;
  [key: string]: unknown;
}

/** Colour for a return: red (-maxAbs) .. neutral .. green (+maxAbs). */
export function heatColor(change: number | null, maxAbs: number) {
  if (change == null) return "#3b4558";
  const t = Math.max(-1, Math.min(1, change / maxAbs));
  const [r, g, b] = t >= 0 ? [22, 163, 74] : [220, 38, 38];
  const a = 0.25 + 0.75 * Math.abs(t);
  return `rgba(${r}, ${g}, ${b}, ${a.toFixed(2)})`;
}

export function HeatMapChart({ data, maxAbs, format, onSelect }: {
  data: Array<{ name: string; children: HeatCell[] }>;
  maxAbs: number;
  format: (v: number | null) => string;
  onSelect: (symbol: string) => void;
}) {
  const Content = (props: TreemapNode & { change?: number | null }) => {
    const { x, y, width, height, depth, name, change } = props;
    if (depth === 1) {
      return (
        <g>
          <rect x={x} y={y} width={width} height={height} fill="none" stroke="var(--bg)" strokeWidth={3} />
          {width > 80 && height > 18 && (
            <text x={x + 4} y={y + 13} fill="var(--text)" fontSize={11} fontWeight={600} opacity={0.85}>{name}</text>
          )}
        </g>
      );
    }
    if (depth !== 2) return null;
    const showName = width > 34 && height > 22;
    return (
      <g style={{ cursor: "pointer" }} onClick={() => onSelect(String(name))}>
        <rect x={x} y={y} width={width} height={height} fill={heatColor(change ?? null, maxAbs)} stroke="var(--bg)" strokeWidth={1} />
        {showName && (
          <>
            <text x={x + width / 2} y={y + height / 2} textAnchor="middle" fill="#fff" fontSize={Math.min(14, width / 5)} fontWeight={600}>{name}</text>
            {height > 38 && (
              <text x={x + width / 2} y={y + height / 2 + 14} textAnchor="middle" fill="#fff" fontSize={10} opacity={0.9}>{format(change ?? null)}</text>
            )}
          </>
        )}
      </g>
    );
  };
  return (
    <ResponsiveContainer width="100%" height={620}>
      <Treemap data={data} dataKey="size" isAnimationActive={false} content={<Content {...({} as TreemapNode)} />} />
    </ResponsiveContainer>
  );
}

export interface Overlay {
  name: string;
  values: Array<number | null>;
  color: string;
  dashed?: boolean;
}

/** Candles + overlays + optional volume (pane 0), then optional RSI and MACD panes.
 * `data` and every series array are aligned by index. */
export function TechnicalChart({ data, overlays, rsi, macd, volume = false, height = 640 }: {
  data: Candle[];
  overlays: Overlay[];
  rsi?: Array<number | null>;
  macd?: { line: Array<number | null>; signal: Array<number | null>; hist: Array<number | null> };
  volume?: boolean;
  height?: number;
}) {
  const c = useColors();
  const { ref } = useChart(height, (chart) => {
    const t = (i: number) => data[i].date as Time;
    const points = (vals: Array<number | null>) =>
      vals.flatMap((v, i) => (v == null ? [] : [{ time: t(i), value: v }]));

    const candles = chart.addSeries(CandlestickSeries, {
      upColor: c.up, downColor: c.down, borderVisible: false, wickUpColor: c.up, wickDownColor: c.down,
    });
    candles.setData(data.map((d, i) => ({
      time: t(i), open: d.open ?? d.close, high: d.high ?? d.close, low: d.low ?? d.close, close: d.close,
    })));
    for (const o of overlays) {
      chart.addSeries(LineSeries, {
        color: o.color, lineWidth: 1, lineStyle: o.dashed ? LineStyle.Dashed : LineStyle.Solid,
        priceLineVisible: false, lastValueVisible: false, crosshairMarkerVisible: false,
      }).setData(points(o.values));
    }
    if (volume) {
      const vol = chart.addSeries(HistogramSeries, { priceScaleId: "vol", priceFormat: { type: "volume" }, lastValueVisible: false, priceLineVisible: false });
      chart.priceScale("vol").applyOptions({ scaleMargins: { top: 0.82, bottom: 0 } });
      candles.priceScale().applyOptions({ scaleMargins: { top: 0.05, bottom: 0.2 } });
      vol.setData(data.map((d, i) => ({
        time: t(i), value: d.volume, color: (d.close >= (d.open ?? d.close) ? c.up : c.down) + "55",
      })));
    }

    let pane = 0;
    const factors = [1];
    if (rsi) {
      pane += 1;
      factors.push(0.3);
      const rsiSeries = chart.addSeries(LineSeries, { color: c.accent, lineWidth: 1, priceLineVisible: false }, pane);
      rsiSeries.setData(points(rsi));
      for (const level of [70, 30]) {
        rsiSeries.createPriceLine({ price: level, color: c.text, lineStyle: LineStyle.Dashed, lineWidth: 1, axisLabelVisible: true, title: "" });
      }
    }
    if (macd) {
      pane += 1;
      factors.push(0.35);
      chart.addSeries(HistogramSeries, { priceLineVisible: false, lastValueVisible: false }, pane).setData(
        macd.hist.flatMap((v, i) => (v == null ? [] : [{ time: t(i), value: v, color: (v >= 0 ? c.up : c.down) + "99" }])),
      );
      chart.addSeries(LineSeries, { color: c.accent, lineWidth: 1, priceLineVisible: false, lastValueVisible: false }, pane).setData(points(macd.line));
      chart.addSeries(LineSeries, { color: "#f59e0b", lineWidth: 1, priceLineVisible: false, lastValueVisible: false }, pane).setData(points(macd.signal));
    }
    // Relative pane sizes (fixed pixel heights get overridden by autoSize).
    const panes = chart.panes();
    factors.forEach((f, i) => panes[i]?.setStretchFactor(f));
  }, [data, overlays, rsi, macd, volume]);
  return <div ref={ref} />;
}
