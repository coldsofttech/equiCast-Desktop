import { describe, expect, it } from 'vitest';
import {
  aggregate,
  availablePeriods,
  dateLabel,
  intradayInterval,
  nearest,
  periodStart,
  sliceBars,
  sliceHourly,
  stampLabel,
  toBars,
  toIntradayBars,
} from './priceSeries.js';

/**
 * @param {string} date
 * @param {number} [close]
 */
const bar = (date, close = 1) => ({
  date,
  time: Date.parse(date),
  open: close,
  high: close,
  low: close,
  close,
});

describe('toBars', () => {
  it('turns the parallel lists into one bar per day', () => {
    const bars = toBars({
      dates: ['2024-01-02', '2024-01-03'],
      open: [1, 2],
      high: [3, 4],
      low: [0, 1],
      close: [2, 3],
    });
    expect(bars).toEqual([
      { date: '2024-01-02', time: Date.parse('2024-01-02'), open: 1, high: 3, low: 0, close: 2 },
      { date: '2024-01-03', time: Date.parse('2024-01-03'), open: 2, high: 4, low: 1, close: 3 },
    ]);
  });
});

describe('stampLabel and toIntradayBars', () => {
  it('labels a moment as local YYYY-MM-DD HH:mm', () => {
    expect(stampLabel(new Date(2024, 0, 5, 9, 7).getTime())).toBe('2024-01-05 09:07');
  });

  it('turns the intraday lists into hourly bars', () => {
    const at = new Date(2024, 0, 5, 9, 0);
    const [first] = toIntradayBars({
      times: [at.toISOString()],
      open: [1],
      high: [2],
      low: [0.5],
      close: [1.5],
    });
    expect(first).toEqual({
      date: '2024-01-05 09:00',
      time: at.getTime(),
      open: 1,
      high: 2,
      low: 0.5,
      close: 1.5,
    });
  });
});

describe('periodStart', () => {
  it.each([
    ['1W', '2024-06-08'],
    ['1M', '2024-05-15'],
    ['YTD', '2024-01-01'],
    ['1Y', '2023-06-15'],
    ['5Y', '2019-06-15'],
  ])('starts %s on %s', (key, expected) => {
    expect(periodStart(key, '2024-06-15')).toBe(expected);
  });

  it('has no start for MAX or an unknown key', () => {
    expect(periodStart('MAX', '2024-06-15')).toBeNull();
    expect(periodStart('nope', '2024-06-15')).toBeNull();
  });
});

describe('availablePeriods', () => {
  it('offers only the periods the history reaches back to, then MAX', () => {
    const bars = [bar('2024-01-01'), bar('2024-06-15')];
    expect(availablePeriods(bars)).toEqual(['1W', '1M', '3M', 'YTD', 'MAX']);
  });

  it('offers nothing without bars', () => {
    expect(availablePeriods([])).toEqual([]);
  });
});

describe('intradayInterval', () => {
  it('uses five-minute bars for 1D and 1W and hourly for 1M', () => {
    expect(intradayInterval('1D', [])).toBe('5m');
    expect(intradayInterval('1W', [])).toBe('5m');
    expect(intradayInterval('1M', [])).toBe('1h');
  });

  it('uses daily data for longer periods', () => {
    expect(intradayInterval('3M', [bar('2024-06-15')])).toBeNull();
  });

  it('picks the YTD interval by how old the year is', () => {
    expect(intradayInterval('YTD', [bar('2024-01-05')])).toBe('5m');
    expect(intradayInterval('YTD', [bar('2024-03-15')])).toBe('1h');
    expect(intradayInterval('YTD', [bar('2024-09-15')])).toBeNull();
    expect(intradayInterval('YTD', [])).toBeNull();
  });
});

describe('sliceBars', () => {
  const bars = [bar('2024-06-01'), bar('2024-06-08'), bar('2024-06-15')];

  it('keeps the bars inside the period', () => {
    expect(sliceBars(bars, '1W').map((item) => item.date)).toEqual(['2024-06-08', '2024-06-15']);
  });

  it('returns every bar for MAX, an unknown period or no match', () => {
    expect(sliceBars(bars, 'MAX')).toBe(bars);
    expect(sliceBars(bars, 'nope')).toBe(bars);
    expect(sliceBars([], '1W')).toEqual([]);
  });
});

describe('sliceHourly', () => {
  const hourly = [
    { date: '2024-04-30 15:00', time: Date.UTC(2024, 3, 30, 15) },
    { date: '2024-05-02 10:00', time: Date.UTC(2024, 4, 2, 10) },
    { date: '2024-05-03 10:00', time: Date.UTC(2024, 4, 3, 10) },
    { date: '2024-05-03 11:00', time: Date.UTC(2024, 4, 3, 11) },
  ];

  it('keeps the latest day for 1D', () => {
    expect(sliceHourly(hourly, '1D').map((item) => item.date)).toEqual([
      '2024-05-03 10:00',
      '2024-05-03 11:00',
    ]);
  });

  it('keeps the last seven days for 1W', () => {
    expect(sliceHourly(hourly, '1W')).toHaveLength(4);
  });

  it('keeps the bars from the start of the year for YTD', () => {
    expect(sliceHourly(hourly, 'YTD')).toHaveLength(4);
  });

  it('returns everything for an unknown period or no bars', () => {
    expect(sliceHourly(hourly, '5Y')).toBe(hourly);
    expect(sliceHourly([], '1D')).toEqual([]);
  });
});

describe('aggregate', () => {
  const bars = [
    { date: 'a', time: 1, open: 1, high: 5, low: 1, close: 2 },
    { date: 'b', time: 2, open: 2, high: 9, low: 0, close: 3 },
    { date: 'c', time: 3, open: 3, high: 4, low: 2, close: 4 },
    { date: 'd', time: 4, open: 4, high: 6, low: 3, close: 5 },
  ];

  it('leaves a short series alone', () => {
    expect(aggregate(bars, 4)).toBe(bars);
  });

  it('merges runs keeping each run open, high, low and close', () => {
    expect(aggregate(bars, 2)).toEqual([
      { date: 'b', time: 2, open: 1, high: 9, low: 0, close: 3 },
      { date: 'd', time: 4, open: 3, high: 6, low: 2, close: 5 },
    ]);
  });
});

describe('nearest', () => {
  it('finds the bar closest in time', () => {
    const bars = [{ time: 0 }, { time: 10 }, { time: 20 }];
    expect(nearest(bars, 12)).toBe(1);
    expect(nearest(bars, 19)).toBe(2);
    expect(nearest(bars, -5)).toBe(0);
  });
});

describe('dateLabel', () => {
  it('shows only the year for a span of over two years', () => {
    expect(dateLabel(Date.UTC(2020, 5, 15), 3000)).toBe('2020');
  });

  it('gets finer as the span shrinks', () => {
    const time = Date.UTC(2024, 5, 15, 12, 30);
    expect(dateLabel(time, 200)).toMatch(/Jun/);
    expect(dateLabel(time, 30)).toMatch(/15/);
    expect(dateLabel(time, 1)).toMatch(/\d/);
  });
});

describe('value series', () => {
  it('keeps what a position cost on daily and intraday bars', () => {
    const body = { open: [1], high: [1], low: [1], close: [1], invested: [7] };
    expect(toBars({ ...body, dates: ['2024-01-02'] })[0].invested).toBe(7);
    expect(toIntradayBars({ ...body, times: ['2024-01-02T10:00:00Z'] })[0].invested).toBe(7);
    expect('invested' in toBars({ ...body, invested: undefined, dates: ['2024-01-02'] })[0]).toBe(false);
  });

  it('keeps the last cost of each merged run', () => {
    const bars = [1, 2, 3, 4].map((n) => ({
      date: String(n),
      time: n,
      open: n,
      high: n,
      low: n,
      close: n,
      invested: n * 10,
    }));
    expect(aggregate(bars, 2).map((bar) => bar.invested)).toEqual([20, 40]);
  });
});
