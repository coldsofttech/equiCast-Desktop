import '../price/PriceChart.css';
import '../price/helpers/KeyEvents.css';
import './ValueChart.css';
import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { BsGraphUp } from 'react-icons/bs';
import config from '../../config/config.json';
import { formatPrice } from '../../utils/format.js';
import { PriceLegend } from '../price/helpers/PriceLegend.jsx';
import { PriceReadout } from '../price/helpers/PriceReadout.jsx';
import { PriceSvg } from '../price/helpers/PriceSvg.jsx';
import { PriceToolbar } from '../price/helpers/PriceToolbar.jsx';
import { buildGeometry } from '../price/helpers/priceGeometry.js';
import { DAY_MS, DEFAULT_WIDTH, MARGIN } from '../price/helpers/priceLayout.js';
import {
  aggregate,
  availablePeriods,
  intradayInterval,
  nearest,
  sliceBars,
  sliceHourly,
  stampLabel,
  toBars,
  toIntradayBars,
} from '../price/helpers/priceSeries.js';
import { useSeries } from './useSeries.js';
import { ValueComparePicker } from './ValueComparePicker.jsx';

const { maxPoints: MAX_POINTS } = config.charts.price;
const MODES = ['Line', 'Area'];
const NO_BARS = /** @type {import('../price/helpers/priceSeries.js').Bar[]} */ ([]);

/**
 * How something that is held, such as a pie, was worth over time, with what it cost drawn as a
 * dashed line. It offers the instrument chart's periods, with the day and short periods drawn
 * from intraday bars that reload every `refreshMinutes`. Comparing against another one switches to
 * percentage change since the period began.
 *
 * @param {object} props
 * @param {string} props.name What is charted.
 * @param {string} props.noun What it is, such as `pie`.
 * @param {string} props.currency The currency the values are in.
 * @param {() => Promise<any>} props.loadDaily Loads its daily history.
 * @param {(interval: '5m' | '1h') => Promise<any>} props.loadIntraday Loads its intraday bars.
 * @param {{ id: string, label: string, group: string, icon?: string | null }[]} [props.compareItems] What it can be compared with.
 * @param {(id: string) => Promise<any>} [props.loadCompare] Loads the daily history of a comparison.
 * @param {number} [props.refreshMinutes] Minutes between intraday reloads.
 * @param {string} [props.defaultPeriod] The period shown first; the full range when the history is shorter.
 */
export function ValueChart({
  name,
  noun,
  currency,
  loadDaily,
  loadIntraday,
  compareItems = [],
  loadCompare,
  refreshMinutes = 5,
  defaultPeriod = 'MAX',
}) {
  const { bars, error } = useSeries(loadDaily, toBars);
  const [mode, setMode] = useState('Line');
  const [chosenPeriod, setPeriod] = useState(defaultPeriod);
  const [compare, setCompare] = useState(
    /** @type {{ id: string, label: string } | null} */ (null),
  );
  const [showInvested, setShowInvested] = useState(false);
  const [hover, setHover] = useState(/** @type {number | null} */ (null));
  const svgRef = useRef(/** @type {SVGSVGElement | null} */ (null));
  const [width, setWidth] = useState(DEFAULT_WIDTH);
  const plotHeight = Math.round(Math.min(Math.max(width * 0.3, 240), 380));

  const periods = useMemo(() => (bars ? ['1D', ...availablePeriods(bars)] : []), [bars]);
  const period = periods.length > 0 && !periods.includes(chosenPeriod) ? 'MAX' : chosenPeriod;
  const interval = bars ? intradayInterval(period, bars) : period === '1D' ? '5m' : null;
  const hourlyPeriod = interval !== null;

  const intradayFetcher = useMemo(
    () => (interval ? () => loadIntraday(interval) : null),
    [interval, loadIntraday],
  );
  const intraday = useSeries(intradayFetcher, toIntradayBars, refreshMinutes);
  const intradayBars = intraday.bars ?? NO_BARS;

  const compareFetcher = useMemo(
    () => (compare && loadCompare ? () => loadCompare(compare.id) : null),
    [compare, loadCompare],
  );
  const compareSeries = useSeries(compareFetcher, toBars);
  const comparing = Boolean(compare && compareSeries.bars && !hourlyPeriod);

  // The day view is the last 24 hours up to now, fixed whenever new data or a period arrives.
  // eslint-disable-next-line react-hooks/purity -- the clock is read only when the data or period changes
  const dayNow = useMemo(() => Date.now(), [intraday.bars, period]); // eslint-disable-line react-hooks/exhaustive-deps
  const dayView = period === '1D' && hourlyPeriod && intradayBars.length > 0;
  const visible = useMemo(() => {
    if (!bars) return NO_BARS;
    if (dayView) {
      const from = dayNow - DAY_MS;
      const inDay = intradayBars.filter((bar) => bar.time >= from);
      const before = intradayBars.filter((bar) => bar.time < from).pop();
      const latest = intradayBars[intradayBars.length - 1];
      const flat = (/** @type {number} */ time, /** @type {typeof latest} */ at) => ({
        ...at,
        date: stampLabel(time),
        time,
        open: at.close,
        high: at.close,
        low: at.close,
      });
      return aggregate(
        [flat(from, before ?? inDay[0] ?? latest), ...inDay, flat(dayNow, latest)],
        MAX_POINTS,
      );
    }
    // Until the intraday bars arrive, show the daily ones so the chart never blanks.
    const slice =
      hourlyPeriod && intradayBars.length > 0
        ? sliceHourly(intradayBars, period)
        : sliceBars(bars, period === '1D' ? '1W' : period);
    return aggregate(slice, MAX_POINTS);
  }, [bars, period, intradayBars, hourlyPeriod, dayView, dayNow]);
  // What is drawn leaves out the cost unless asked for, so it does not stretch the axis.
  const plotted = useMemo(
    () => (showInvested ? visible : visible.map((bar) => ({ ...bar, invested: undefined }))),
    [showInvested, visible],
  );
  const compareVisible = useMemo(() => {
    if (!comparing || visible.length === 0) return NO_BARS;
    const start = visible[0].date;
    const slice = sliceBars(compareSeries.bars ?? [], period).filter((bar) => bar.date >= start);
    return aggregate(slice, MAX_POINTS);
  }, [comparing, compareSeries.bars, visible, period]);

  const ready = visible.length > 0;
  useEffect(() => {
    const svg = svgRef.current;
    if (!svg || typeof ResizeObserver === 'undefined') return undefined;
    const observer = new ResizeObserver(([entry]) => {
      const next = Math.round(entry.contentRect.width);
      if (next > 0) setWidth(next);
    });
    observer.observe(svg);
    return () => observer.disconnect();
  }, [ready]);

  const pick = useCallback((/** @type {{ id: string, label: string }} */ item) => {
    setCompare(item);
    setHover(null);
  }, []);

  if (error) {
    return (
      <section className="chart-card">
        <p className="login-error" role="alert">
          {error}
        </p>
      </section>
    );
  }
  if (!bars) {
    return (
      <section className="chart-card" aria-busy="true">
        <div role="status">
          <span className="visually-hidden">Loading chart…</span>
          <span className="chart-skeleton" />
        </div>
      </section>
    );
  }
  if (visible.length === 0) {
    return (
      <section className="chart-card">
        <p className="muted">No value history yet.</p>
      </section>
    );
  }

  const geometry = buildGeometry({
    visible: plotted,
    compareVisible,
    comparing,
    candles: false,
    dayView,
    dayNow,
    slotted: hourlyPeriod && !dayView,
    width,
    plotHeight,
  });
  const { base, compareBase, t0, t1, plotW } = geometry;
  const last = visible[visible.length - 1];
  const shown = (hover != null ? visible.at(hover) : undefined) ?? last;
  const compareLast = compareVisible[compareVisible.length - 1];
  const compareShown =
    hover != null && compareVisible.length > 0
      ? compareVisible[nearest(compareVisible, shown.time)]
      : null;
  const money = (/** @type {number} */ value) => formatPrice(value, currency);
  const label = compare ? { symbol: compare.label, name: compare.label } : null;

  /** @param {import('react').MouseEvent} event */
  function track(event) {
    if (!svgRef.current) return;
    const box = svgRef.current.getBoundingClientRect();
    const px = ((event.clientX - box.left) / box.width) * width;
    setHover(
      geometry.slotted
        ? Math.min(
            Math.max(Math.floor(((px - MARGIN.left) / plotW) * visible.length), 0),
            visible.length - 1,
          )
        : nearest(visible, t0 + ((px - MARGIN.left) / plotW) * (t1 - t0)),
    );
  }

  return (
    <section className="chart-card" aria-label={`${name} value chart`}>
      <PriceToolbar
        comparing={comparing}
        compare={label}
        mode={mode}
        hourlyPeriod={hourlyPeriod}
        periods={periods}
        period={period}
        modes={MODES}
        comparePicker={
          loadCompare ? <ValueComparePicker items={compareItems} noun={noun} onPick={pick} /> : null
        }
        onMode={setMode}
        onPeriod={setPeriod}
        onPick={pick}
        onClear={() => setCompare(null)}
      />
      <PriceLegend
        name={name}
        symbol={name}
        gain={last.close / base - 1}
        comparing={comparing}
        compare={label}
        compareGain={compareLast ? compareLast.close / compareBase - 1 : 0}
        showCurrent={false}
        invested={showInvested ? (last.invested ?? null) : null}
        currency={currency}
      />
      {compareSeries.error && (
        <p className="login-error" role="alert">
          {compareSeries.error}
        </p>
      )}
      <PriceSvg
        svgRef={svgRef}
        symbol={name}
        compareSymbol={compare?.id}
        mode={mode}
        period={period}
        width={width}
        height={plotHeight}
        plotHeight={plotHeight}
        geometry={geometry}
        visible={plotted}
        compareVisible={compareVisible}
        comparing={comparing}
        candles={false}
        current={null}
        hover={hover}
        shown={shown}
        eventsOn={false}
        markers={[]}
        openId={null}
        onOpen={() => {}}
        onTrack={track}
        onLeave={() => setHover(null)}
      />
      <PriceReadout
        shown={showInvested ? shown : { ...shown, invested: undefined }}
        symbol={name}
        comparing={comparing}
        compare={label}
        compareShown={compareShown}
        format={money}
      />
      {!comparing && (
        <div className="key-events-bar">
          <button
            type="button"
            className="key-events-toggle"
            aria-pressed={showInvested}
            onClick={() => setShowInvested((on) => !on)}
          >
            <BsGraphUp aria-hidden="true" /> Show invested
          </button>
        </div>
      )}
    </section>
  );
}
