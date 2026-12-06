/* eslint-disable security/detect-object-injection -- every index is a numeric loop counter over parallel arrays, or a fixed period key */

/**
 * @typedef {object} Bar
 * @property {string} date
 * @property {number} time
 * @property {number} open
 * @property {number} high
 * @property {number} low
 * @property {number} close
 * @property {number} [invested] What the position cost, for a series of a pie's value.
 */

/**
 * Turns the history API's parallel lists into one object per trading day.
 * @param {{ dates: string[], open: number[], high: number[], low: number[], close: number[], invested?: number[] }} history
 * @returns {Bar[]}
 */
export function toBars(history) {
  return history.dates.map((date, i) => ({
    date,
    time: Date.parse(date),
    open: history.open[i],
    high: history.high[i],
    low: history.low[i],
    close: history.close[i],
    ...(history.invested ? { invested: history.invested[i] } : {}),
  }));
}

/**
 * A moment as local `YYYY-MM-DD HH:mm`, the way hourly bars are labelled.
 * @param {number | Date} time
 */
export function stampLabel(time) {
  /** @param {number} n */
  const pad = (n) => String(n).padStart(2, '0');
  const at = new Date(time);
  return `${at.getFullYear()}-${pad(at.getMonth() + 1)}-${pad(at.getDate())} ${pad(at.getHours())}:${pad(at.getMinutes())}`;
}

/**
 * Turns the intraday API's parallel lists into one object per hourly bar.
 * @param {{ times: string[], open: number[], high: number[], low: number[], close: number[], invested?: number[] }} intraday
 * @returns {Bar[]}
 */
export function toIntradayBars(intraday) {
  return intraday.times.map((stamp, i) => {
    const at = new Date(stamp);
    return {
      date: stampLabel(at.getTime()),
      time: at.getTime(),
      open: intraday.open[i],
      high: intraday.high[i],
      low: intraday.low[i],
      close: intraday.close[i],
      ...(intraday.invested ? { invested: intraday.invested[i] } : {}),
    };
  });
}

/** @param {Date} date */
const iso = (date) => date.toISOString().slice(0, 10);

/**
 * @param {string} last The latest day, as `YYYY-MM-DD`.
 * @param {number} months
 */
function monthsBack(last, months) {
  const day = new Date(`${last}T00:00:00Z`);
  day.setUTCMonth(day.getUTCMonth() - months);
  return iso(day);
}

/**
 * @param {string} last The latest day, as `YYYY-MM-DD`.
 * @param {number} days
 */
function daysBack(last, days) {
  const day = new Date(`${last}T00:00:00Z`);
  day.setUTCDate(day.getUTCDate() - days);
  return iso(day);
}

/**
 * Every period the chart can offer, with the date it starts from given the latest trading day.
 * @type {{ key: string, from: (last: string) => string }[]}
 */
const PERIODS = [
  { key: '1W', from: (last) => daysBack(last, 7) },
  { key: '1M', from: (last) => monthsBack(last, 1) },
  { key: '3M', from: (last) => monthsBack(last, 3) },
  { key: '6M', from: (last) => monthsBack(last, 6) },
  { key: 'YTD', from: (last) => `${last.slice(0, 4)}-01-01` },
  { key: '1Y', from: (last) => monthsBack(last, 12) },
  { key: '2Y', from: (last) => monthsBack(last, 24) },
  { key: '3Y', from: (last) => monthsBack(last, 36) },
  { key: '5Y', from: (last) => monthsBack(last, 60) },
  { key: '10Y', from: (last) => monthsBack(last, 120) },
];

/**
 * The date a period starts from given its last day, or null for a period the chart lacks (MAX).
 * @param {string} key
 * @param {string} last
 */
export function periodStart(key, last) {
  return PERIODS.find((period) => period.key === key)?.from(last) ?? null;
}

/**
 * The periods the history actually covers, shortest first, ending with MAX. A period is offered
 * only when the first trading day is on or before its start, so a young listing shows fewer.
 * @param {Bar[]} bars
 */
export function availablePeriods(bars) {
  if (bars.length === 0) return [];
  const first = bars[0].date;
  const last = bars[bars.length - 1].date;
  const covered = PERIODS.filter((period) => first <= period.from(last)).map(
    (period) => period.key,
  );
  return [...covered, 'MAX'];
}

/**
 * The intraday bar size a period is drawn from: five-minute for 1D and 1W, hourly for 1M, and for
 * YTD five-minute while the year is under a week old and hourly while it is under six months.
 * Everything longer uses daily data (null).
 * @param {string} period
 * @param {Bar[]} bars
 * @returns {'5m' | '1h' | null}
 */
export function intradayInterval(period, bars) {
  if (['1D', '1W'].includes(period)) return '5m';
  if (period === '1M') return '1h';
  if (period !== 'YTD' || bars.length === 0) return null;
  const last = bars[bars.length - 1].date;
  const start = `${last.slice(0, 4)}-01-01`;
  if (start >= daysBack(last, 7)) return '5m';
  return start > monthsBack(last, 6) ? '1h' : null;
}

/**
 * The hourly bars inside a period, ending at the latest bar.
 * @template {Pick<Bar, 'date' | 'time'>} T
 * @param {T[]} hourly
 * @param {string} period
 */
export function sliceHourly(hourly, period) {
  if (hourly.length === 0) return hourly;
  const last = hourly[hourly.length - 1];
  const day = last.date.slice(0, 10);
  /** @type {Record<string, () => number>} */
  const starts = {
    '1D': () => hourly.findIndex((bar) => bar.date.slice(0, 10) === day),
    '1W': () => hourly.findIndex((bar) => bar.time >= last.time - 7 * 86_400_000),
    '1M': () => {
      const start = new Date(last.time);
      start.setMonth(start.getMonth() - 1);
      return hourly.findIndex((bar) => bar.time >= start.getTime());
    },
    YTD: () => hourly.findIndex((bar) => bar.date >= `${day.slice(0, 4)}-01-01`),
  };
  const from = starts[period];
  const index = from ? from() : -1;
  return index === -1 ? hourly : hourly.slice(index);
}

/**
 * The bars inside a period (all of them for MAX).
 * @param {Bar[]} bars
 * @param {string} period
 */
export function sliceBars(bars, period) {
  if (period === 'MAX' || bars.length === 0) return bars;
  const found = PERIODS.find((item) => item.key === period);
  if (!found) return bars;
  const start = found.from(bars[bars.length - 1].date);
  const index = bars.findIndex((bar) => bar.date >= start);
  return index === -1 ? bars : bars.slice(index);
}

/**
 * Merges runs of consecutive bars so at most `max` remain, keeping each run's true open/high/low/close.
 * @param {Bar[]} bars
 * @param {number} max
 */
export function aggregate(bars, max) {
  if (bars.length <= max) return bars;
  const size = Math.ceil(bars.length / max);
  const out = [];
  for (let i = 0; i < bars.length; i += size) {
    const run = bars.slice(i, i + size);
    const end = run[run.length - 1];
    out.push({
      date: end.date,
      time: end.time,
      open: run[0].open,
      high: Math.max(...run.map((bar) => bar.high)),
      low: Math.min(...run.map((bar) => bar.low)),
      close: end.close,
      ...(end.invested === undefined ? {} : { invested: end.invested }),
    });
  }
  return out;
}

/**
 * The index of the bar nearest in time to `time`.
 * @param {Pick<Bar, 'time'>[]} bars
 * @param {number} time
 */
export function nearest(bars, time) {
  let best = 0;
  for (let i = 1; i < bars.length; i += 1) {
    if (Math.abs(bars[i].time - time) < Math.abs(bars[best].time - time)) best = i;
  }
  return best;
}

/**
 * Axis label for a date, getting coarser as the span grows.
 * @param {number} time
 * @param {number} spanDays
 */
export function dateLabel(time, spanDays) {
  const date = new Date(time);
  if (spanDays <= 1.5) {
    return new Intl.DateTimeFormat(undefined, { hour: '2-digit', minute: '2-digit' }).format(date);
  }
  if (spanDays > 365 * 2) return String(date.getUTCFullYear());
  /** @type {Intl.DateTimeFormatOptions} */
  const options =
    spanDays > 90
      ? { month: 'short', year: '2-digit', timeZone: 'UTC' }
      : { day: 'numeric', month: 'short', timeZone: 'UTC' };
  return new Intl.DateTimeFormat(undefined, options).format(date);
}
