// Technical indicators computed in the browser from daily closes.
// Each function returns an array aligned with the input (null while warming up).

export type Series = Array<number | null>;

export function sma(values: number[], n: number): Series {
  const out: Series = [];
  let sum = 0;
  values.forEach((v, i) => {
    sum += v;
    if (i >= n) sum -= values[i - n];
    out.push(i >= n - 1 ? sum / n : null);
  });
  return out;
}

export function ema(values: number[], n: number): Series {
  const k = 2 / (n + 1);
  let prev: number | null = null;
  return values.map((v, i) => {
    prev = prev === null ? v : v * k + prev * (1 - k);
    return i >= n - 1 ? prev : null;
  });
}

export function bollinger(values: number[], n = 20, mult = 2) {
  const mid = sma(values, n);
  const upper: Series = [], lower: Series = [];
  values.forEach((_, i) => {
    const m = mid[i];
    if (m === null) {
      upper.push(null);
      lower.push(null);
      return;
    }
    const window = values.slice(i - n + 1, i + 1);
    const sd = Math.sqrt(window.reduce((a, v) => a + (v - m) ** 2, 0) / (n - 1));
    upper.push(m + mult * sd);
    lower.push(m - mult * sd);
  });
  return { mid, upper, lower };
}

/** Wilder's RSI (same definition as the model's rsi_14 feature). */
export function rsi(values: number[], n = 14): Series {
  const out: Series = [null];
  let gain = 0, loss = 0;
  for (let i = 1; i < values.length; i++) {
    const d = values[i] - values[i - 1];
    const g = Math.max(d, 0), l = Math.max(-d, 0);
    if (i <= n) {
      gain += g / n;
      loss += l / n;
    } else {
      gain = (gain * (n - 1) + g) / n;
      loss = (loss * (n - 1) + l) / n;
    }
    out.push(i < n ? null : loss === 0 ? 100 : 100 - 100 / (1 + gain / loss));
  }
  return out;
}

export function macd(values: number[], fast = 12, slow = 26, signal = 9) {
  const f = ema(values, fast), s = ema(values, slow);
  const line = values.map((_, i) => (f[i] !== null && s[i] !== null ? f[i]! - s[i]! : null));
  const start = line.findIndex((v) => v !== null);
  const sig: Series = values.map(() => null);
  if (start >= 0) {
    const tail = ema(line.slice(start) as number[], signal);
    tail.forEach((v, j) => (sig[start + j] = v));
  }
  const hist = line.map((v, i) => (v !== null && sig[i] !== null ? v - sig[i]! : null));
  return { line, signal: sig, hist };
}

/** Slow stochastic oscillator (14, 3, 3): %K smoothed over 3, %D = 3-period average of %K. */
export function stochastic(high: number[], low: number[], close: number[], n = 14, smoothK = 3, smoothD = 3) {
  const raw = close.map((c, i) => {
    if (i < n - 1) return null;
    const hh = Math.max(...high.slice(i - n + 1, i + 1)), ll = Math.min(...low.slice(i - n + 1, i + 1));
    return hh === ll ? 50 : (100 * (c - ll)) / (hh - ll);
  });
  const smooth = (s: Series, m: number): Series =>
    s.map((_, i) => {
      const w = s.slice(Math.max(0, i - m + 1), i + 1);
      return w.length === m && w.every((v) => v !== null) ? (w as number[]).reduce((a, b) => a + b, 0) / m : null;
    });
  const k = smooth(raw, smoothK);
  return { k, d: smooth(k, smoothD) };
}

/** Wilder's Average Directional Index: trend strength (above ~25 = strong trend), no direction. */
export function adx(high: number[], low: number[], close: number[], n = 14): Series {
  const out: Series = close.map(() => null);
  let tr = 0, pdm = 0, ndm = 0, adxVal: number | null = null;
  const dxs: number[] = [];
  for (let i = 1; i < close.length; i++) {
    const up = high[i] - high[i - 1], down = low[i - 1] - low[i];
    const t = Math.max(high[i] - low[i], Math.abs(high[i] - close[i - 1]), Math.abs(low[i] - close[i - 1]));
    const p = up > down && up > 0 ? up : 0, m = down > up && down > 0 ? down : 0;
    if (i <= n) {
      tr += t; pdm += p; ndm += m;
      if (i < n) continue;
    } else {
      tr = tr - tr / n + t; pdm = pdm - pdm / n + p; ndm = ndm - ndm / n + m;
    }
    const pdi = tr ? (100 * pdm) / tr : 0, ndi = tr ? (100 * ndm) / tr : 0;
    const dx = pdi + ndi ? (100 * Math.abs(pdi - ndi)) / (pdi + ndi) : 0;
    if (adxVal === null) {
      dxs.push(dx);
      if (dxs.length === n) adxVal = dxs.reduce((a, b) => a + b, 0) / n;
    } else {
      adxVal = (adxVal * (n - 1) + dx) / n;
    }
    out[i] = adxVal;
  }
  return out;
}
