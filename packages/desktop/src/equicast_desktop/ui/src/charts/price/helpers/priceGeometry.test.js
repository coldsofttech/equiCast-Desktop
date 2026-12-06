import { describe, expect, it } from 'vitest';
import { buildGeometry } from './priceGeometry.js';
import { DAY_MS, MARGIN } from './priceLayout.js';

/**
 * @param {number} time
 * @param {number} close
 * @param {number} [low]
 * @param {number} [high]
 */
const bar = (time, close, low = close, high = close) => ({ time, open: close, high, low, close });

// 176 wide leaves a 100px plot after the margins; 100 high leaves 60px.
const WIDTH = MARGIN.left + MARGIN.right + 100;
const HEIGHT = MARGIN.top + MARGIN.bottom + 60;

const options = (overrides = {}) => ({
  visible: [bar(0, 100), bar(DAY_MS, 110), bar(2 * DAY_MS, 120)],
  compareVisible: [],
  comparing: false,
  candles: false,
  dayView: false,
  dayNow: 0,
  slotted: false,
  width: WIDTH,
  plotHeight: HEIGHT,
  ...overrides,
});

describe('buildGeometry', () => {
  it('pads the axis around the data', () => {
    const geometry = buildGeometry(options());
    // A 20-point span is padded by 5% on each side.
    expect(geometry.min).toBeCloseTo(99);
    expect(geometry.max).toBeCloseTo(121);
  });

  it('never pads a price axis below zero', () => {
    const geometry = buildGeometry(options({ visible: [bar(0, 0.5), bar(DAY_MS, 100)] }));
    expect(geometry.min).toBeGreaterThanOrEqual(0);
  });

  it('spans highs and lows for candles', () => {
    const geometry = buildGeometry(
      options({ candles: true, visible: [bar(0, 100, 80, 130), bar(DAY_MS, 110, 90, 120)] }),
    );
    expect(geometry.min).toBeLessThan(80);
    expect(geometry.max).toBeGreaterThan(130);
  });

  it('places the first and last bars at the plot edges by time', () => {
    const geometry = buildGeometry(options());
    expect(geometry.x(0)).toBe(MARGIN.left);
    expect(geometry.x(2 * DAY_MS)).toBe(MARGIN.left + 100);
  });

  it('centres a single moment on the plot', () => {
    const geometry = buildGeometry(options({ visible: [bar(0, 100)] }));
    expect(geometry.x(0)).toBe(MARGIN.left + 50);
  });

  it('gives each bar an even slot when slotted', () => {
    const geometry = buildGeometry(options({ slotted: true }));
    expect(geometry.x(0)).toBeCloseTo(MARGIN.left + 100 / 6);
    expect(geometry.x(DAY_MS)).toBeCloseTo(MARGIN.left + 50);
    expect(geometry.step).toBeCloseTo(100 / 3);
  });

  it('runs the day view over the last 24 hours', () => {
    const dayNow = 10 * DAY_MS;
    const geometry = buildGeometry(options({ dayView: true, dayNow }));
    expect(geometry.t0).toBe(dayNow - DAY_MS);
    expect(geometry.t1).toBe(dayNow);
    expect(geometry.spanDays).toBe(1);
  });

  it('draws higher prices nearer the top', () => {
    const geometry = buildGeometry(options());
    expect(geometry.y(120)).toBeLessThan(geometry.y(100));
  });

  it('builds a path that starts with a move and continues with lines', () => {
    const geometry = buildGeometry(options());
    const path = geometry.path(options().visible, geometry.base);
    expect(path.split(' ')).toHaveLength(6);
    expect(path.startsWith('M')).toBe(true);
    expect(path.match(/L/g)).toHaveLength(2);
  });

  it('shows change since the start when comparing', () => {
    const compareVisible = [bar(0, 50), bar(DAY_MS, 75)];
    const geometry = buildGeometry(options({ comparing: true, compareVisible }));
    expect(geometry.base).toBe(100);
    expect(geometry.compareBase).toBe(50);
    expect(geometry.value(bar(0, 150), 100)).toBeCloseTo(0.5);
    expect(geometry.max).toBeGreaterThan(0.5);
    expect(geometry.axis(0.25)).toBe('25%');
  });

  it('formats the axis as a price when not comparing', () => {
    const geometry = buildGeometry(options());
    expect(geometry.axis(5)).toMatch(/5[.,]00$/);
  });

  it('offers evenly spaced ticks from the minimum to the maximum', () => {
    const geometry = buildGeometry(options());
    expect(geometry.yTicks[0]).toBeCloseTo(geometry.min);
    expect(geometry.yTicks[geometry.yTicks.length - 1]).toBeCloseTo(geometry.max);
    expect(geometry.xTicks).toHaveLength(5);
    expect(geometry.xTicks[0]).toBe(0);
    expect(geometry.xTicks[4]).toBe(2 * DAY_MS);
  });

  it('takes x ticks from the bars when slotted', () => {
    const geometry = buildGeometry(options({ slotted: true }));
    expect(geometry.xTicks[0]).toBe(0);
    expect(geometry.xTicks[4]).toBe(2 * DAY_MS);
  });
});

describe('buildGeometry with a cost line', () => {
  const withCost = (time, close, invested) => ({ ...bar(time, close), invested });

  it('draws a cost path and stretches the axis to it', () => {
    const geometry = buildGeometry(
      options({ visible: [withCost(0, 100, 20), withCost(DAY_MS, 110, 20)] }),
    );
    expect(geometry.investedPath).toMatch(/^M.* L/);
    expect(geometry.min).toBeLessThanOrEqual(20);
  });

  it('has no cost path for plain bars or while comparing', () => {
    expect(buildGeometry(options()).investedPath).toBe('');
    const visible = [withCost(0, 100, 20), withCost(DAY_MS, 110, 20)];
    const comparing = buildGeometry(
      options({ visible, compareVisible: visible, comparing: true }),
    );
    expect(comparing.investedPath).toBe('');
  });
});
