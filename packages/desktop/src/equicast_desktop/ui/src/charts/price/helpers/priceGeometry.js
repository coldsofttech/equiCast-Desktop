import config from '../../../config/config.json';
import { DAY_MS, MARGIN } from './priceLayout.js';
import { price } from './priceFormat.js';

const { ticks: TICKS } = config.charts.price;

/** @typedef {{ time: number, open: number, high: number, low: number, close: number }} Bar */

/**
 * Scales and paths for the plot: where each bar sits, how tall the axis is and what the ticks read.
 * With a comparison both lines are shown as change since the period began.
 * @param {object} args
 * @param {Bar[]} args.visible Bars of the main instrument inside the period.
 * @param {Bar[]} args.compareVisible Bars of the compared instrument (empty when not comparing).
 * @param {boolean} args.comparing Whether lines are shown as change since the period began.
 * @param {boolean} args.candles Whether candles are drawn, so the axis spans highs and lows.
 * @param {boolean} args.dayView Whether the x axis runs on real time over the last day.
 * @param {number} args.dayNow The end of the day view, in milliseconds.
 * @param {boolean} args.slotted Whether bars are spaced evenly, one slot per bar.
 * @param {number} args.width Width of the whole chart.
 * @param {number} args.plotHeight Height of the whole chart.
 */
export function buildGeometry({
  visible,
  compareVisible,
  comparing,
  candles,
  dayView,
  dayNow,
  slotted,
  width,
  plotHeight,
}) {
  const base = visible[0].close;
  const compareBase = compareVisible[0]?.close;
  /**
   * @param {Bar} bar
   * @param {number} origin The close the change is measured from.
   */
  const value = (bar, origin) => (comparing ? bar.close / origin - 1 : bar.close);
  const lows = candles ? visible.map((bar) => bar.low) : visible.map((bar) => value(bar, base));
  const highs = candles ? visible.map((bar) => bar.high) : visible.map((bar) => value(bar, base));
  const hasInvested = !comparing && !candles && visible.every((bar) => bar.invested !== undefined);
  if (hasInvested) {
    for (const bar of visible) {
      lows.push(bar.invested ?? 0);
      highs.push(bar.invested ?? 0);
    }
  }
  for (const bar of compareVisible) {
    lows.push(value(bar, compareBase));
    highs.push(value(bar, compareBase));
  }
  const rawMin = Math.min(...lows);
  const rawMax = Math.max(...highs);
  const pad = (rawMax - rawMin || Math.abs(rawMax) || 1) * 0.05;
  // Prices never go below zero, so don't pad the axis under it.
  const min = !comparing && rawMin >= 0 ? Math.max(rawMin - pad, 0) : rawMin - pad;
  const max = rawMax + pad;

  const t0 = dayView ? dayNow - DAY_MS : visible[0].time;
  const t1 = dayView ? dayNow : visible[visible.length - 1].time;
  const plotW = width - MARGIN.left - MARGIN.right;
  const plotH = plotHeight - MARGIN.top - MARGIN.bottom;
  // Candles and intraday lines are spaced evenly, one slot per bar, so nights, weekends and
  // holidays leave no gaps. Only the day view runs on real time.
  const slots = slotted ? new Map(visible.map((bar, i) => [bar.time, i])) : null;
  /** @param {number} time */
  const x = (time) =>
    slots?.has(time)
      ? MARGIN.left + (((slots.get(time) ?? 0) + 0.5) / visible.length) * plotW
      : MARGIN.left + (t1 === t0 ? plotW / 2 : ((time - t0) / (t1 - t0)) * plotW);
  /** @param {number} v */
  const y = (v) => MARGIN.top + (1 - (v - min) / (max - min)) * plotH;
  /**
   * @param {Bar[]} series
   * @param {number} origin
   */
  const path = (series, origin) =>
    series
      .map(
        (bar, i) =>
          `${i === 0 ? 'M' : 'L'}${x(bar.time).toFixed(1)} ${y(value(bar, origin)).toFixed(1)}`,
      )
      .join(' ');

  const investedPath = hasInvested
    ? visible
        .map((bar, i) => `${i === 0 ? 'M' : 'L'}${x(bar.time).toFixed(1)} ${y(bar.invested ?? 0).toFixed(1)}`)
        .join(' ')
    : '';

  return {
    base,
    investedPath,
    compareBase,
    value,
    min,
    max,
    t0,
    t1,
    plotW,
    plotH,
    slotted,
    x,
    y,
    path,
    spanDays: (t1 - t0) / DAY_MS,
    /** @param {number} v */
    axis: (v) => (comparing ? `${(v * 100).toFixed(0)}%` : price(v)),
    yTicks: Array.from({ length: TICKS }, (_, i) => min + ((max - min) * i) / (TICKS - 1)),
    xTicks: Array.from({ length: 5 }, (_, i) =>
      slotted ? visible[Math.round((i * (visible.length - 1)) / 4)].time : t0 + ((t1 - t0) * i) / 4,
    ),
    step: Math.min(plotW / visible.length, 48),
  };
}
