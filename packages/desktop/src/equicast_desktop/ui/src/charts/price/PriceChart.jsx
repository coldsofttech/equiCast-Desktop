import './PriceChart.css';
import { useEffect, useMemo, useRef, useState } from 'react';
import { BsCalendar2Event } from 'react-icons/bs';
import config from '../../config/config.json';
import { normalise } from './helpers/compareTypes.js';
import { EventFilters, EventPopover } from './helpers/KeyEvents.jsx';
import { EVENT_KINDS, placeEvents } from './helpers/keyEvents.js';
import { PriceLegend } from './helpers/PriceLegend.jsx';
import { PriceReadout } from './helpers/PriceReadout.jsx';
import { PriceSvg } from './helpers/PriceSvg.jsx';
import { PriceToolbar } from './helpers/PriceToolbar.jsx';
import { buildGeometry } from './helpers/priceGeometry.js';
import { DAY_MS, DEFAULT_WIDTH, MARGIN, STRIP_HEIGHT } from './helpers/priceLayout.js';
import {
  aggregate,
  availablePeriods,
  nearest,
  sliceBars,
  sliceHourly,
  stampLabel,
  intradayInterval,
} from './helpers/priceSeries.js';
import { useEvents, useHistory, useIntraday } from './helpers/usePriceData.js';

const { maxPoints: MAX_POINTS, maxCandles: MAX_CANDLES } = config.charts.price;
/** @type {NonNullable<ReturnType<typeof useIntraday>>['bars']} */
const NO_BARS = [];

/**
 * Price history for one instrument as a line, area or candle chart. The period buttons only
 * offer ranges the history covers. Comparing against a second instrument switches to percentage
 * change from the start of the period.
 *
 * @param {object} props
 * @param {string} props.symbol
 * @param {string} [props.name]
 * @param {string} [props.instrumentType]
 * @param {number | null} [props.livePrice]
 * @param {number | null} [props.averagePrice] Average price paid, drawn as a dashed line.
 * @param {string} [props.currency] Currency the instrument is quoted in.
 * @param {number} [props.refreshMinutes]
 * @param {string} [props.defaultPeriod]
 */
export function PriceChart({
  symbol,
  name = '',
  instrumentType = '',
  livePrice = null,
  averagePrice = null,
  currency,
  refreshMinutes = 5,
  defaultPeriod = 'MAX',
}) {
  const { bars, error } = useHistory(symbol);
  const [mode, setMode] = useState('Line');
  const [chosenPeriod, setPeriod] = useState(defaultPeriod);
  const [compare, setCompare] = useState(/** @type {{ symbol: string } | null} */ (null));
  const { bars: compareBars, error: compareError } = useHistory(compare?.symbol ?? '');
  const [hover, setHover] = useState(/** @type {number | null} */ (null));
  const [showEvents, setShowEvents] = useState(false);
  const [kinds, setKinds] = useState(() => new Set(EVENT_KINDS.map((kind) => kind.type)));
  const [openId, setOpenId] = useState(/** @type {string | null} */ (null));
  const { events, error: eventsError } = useEvents(
    symbol,
    // An index, a future, a currency or a coin has no splits, dividends, earnings or analyst actions to mark.
    !['index', 'future', 'currency', 'cryptocurrency'].includes(normalise(instrumentType)),
  );
  // The switch only appears for an instrument that has events to show.
  const eventsOn = showEvents && (events?.length ?? 0) > 0;
  const svgRef = useRef(/** @type {SVGSVGElement | null} */ (null));
  // Drawn at its real pixel width so text and strokes keep their size on wide screens.
  const [width, setWidth] = useState(DEFAULT_WIDTH);
  const plotHeight = Math.round(Math.min(Math.max(width * 0.3, 240), 380));
  const height = plotHeight + (eventsOn ? STRIP_HEIGHT : 0);

  // A period the history no longer covers falls back to the full range.
  const periods = useMemo(() => (bars ? ['1D', ...availablePeriods(bars)] : []), [bars]);
  const period = periods.length > 0 && !periods.includes(chosenPeriod) ? 'MAX' : chosenPeriod;

  // A new instrument starts without a comparison or hover, and a changed view closes the popover.
  const [prevSymbol, setPrevSymbol] = useState(symbol);
  if (prevSymbol !== symbol) {
    setPrevSymbol(symbol);
    setCompare(null);
    setHover(null);
  }
  const viewKey = [symbol, period, eventsOn, kinds, mode, compare];
  const [prevViewKey, setPrevViewKey] = useState(viewKey);
  if (viewKey.some((value, i) => value !== prevViewKey.at(i))) {
    setPrevViewKey(viewKey);
    setOpenId(null);
  }

  const interval = bars ? intradayInterval(period, bars) : period === '1D' ? '5m' : null;
  const hourlyPeriod = interval !== null;
  const intraday = useIntraday(symbol, interval, refreshMinutes);
  const intradayBars = intraday?.bars ?? NO_BARS;

  // Hourly views have no matching comparison data, so the search is offered on daily periods only.
  const comparing = Boolean(compare && compareBars && !hourlyPeriod);
  const candles = mode === 'Candles' && !comparing;
  // The day view is the last 24 hours up to now, fixed whenever new data or a new price arrives.
  // eslint-disable-next-line react-hooks/purity -- the clock is read only when the data or period changes
  const dayNow = useMemo(() => Date.now(), [intraday, livePrice, period]); // eslint-disable-line react-hooks/exhaustive-deps
  // Candles show the latest session instead, since a weekend leaves this window empty.
  const dayView = period === '1D' && hourlyPeriod && intradayBars.length > 0 && !candles;
  const visible = useMemo(() => {
    if (!bars) return [];
    if (dayView) {
      const from = dayNow - DAY_MS;
      const all = intradayBars;
      const inDay = all.filter((bar) => bar.time >= from);
      const price = livePrice ?? all[all.length - 1].close;
      const flat = (/** @type {number} */ time, /** @type {number} */ close) => ({
        date: stampLabel(time),
        time,
        open: close,
        high: close,
        low: close,
        close,
      });
      // Where the vendor has no bars (overnight, weekends, or since the last bar) the line stays
      // flat at the last known price instead of leaving the chart blank.
      const before = all.filter((bar) => bar.time < from).pop();
      const start = flat(from, before?.close ?? inDay[0]?.close ?? price);
      return aggregate([start, ...inDay, flat(dayNow, price)], MAX_POINTS);
    }
    // Until the hourly bars arrive, show the daily ones so the chart never blanks.
    const slice =
      hourlyPeriod && intradayBars.length > 0
        ? sliceHourly(intradayBars, period)
        : sliceBars(bars, period === '1D' ? '1W' : period);
    return aggregate(slice, candles ? MAX_CANDLES : MAX_POINTS);
  }, [bars, period, candles, intradayBars, hourlyPeriod, livePrice, dayView, dayNow]);
  const compareVisible = useMemo(() => {
    if (!comparing || visible.length === 0) return [];
    const start = visible[0].date;
    const slice = sliceBars(compareBars ?? [], period).filter((bar) => bar.date >= start);
    return aggregate(slice, MAX_POINTS);
  }, [comparing, compareBars, visible, period]);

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
        <p className="muted">No price history yet.</p>
      </section>
    );
  }

  const slotted = candles || (hourlyPeriod && !dayView);
  const geometry = buildGeometry({
    visible,
    compareVisible,
    comparing,
    candles,
    dayView,
    dayNow,
    slotted,
    width,
    plotHeight,
  });
  const { base, compareBase, t0, t1, plotW, x } = geometry;

  const last = visible[visible.length - 1];
  const current = livePrice ?? last.close;
  const shown = (hover != null ? visible.at(hover) : undefined) ?? last;
  const gain = last.close / base - 1;
  const compareLast = compareVisible[compareVisible.length - 1];
  const compareGain = compareLast ? compareLast.close / compareBase - 1 : 0;
  const compareShown =
    hover != null && compareVisible.length > 0
      ? compareVisible[nearest(compareVisible, shown.time)]
      : null;

  /** @type {Map<string, number>} */
  const countByKind = new Map();
  for (const { type } of events ?? []) countByKind.set(type, (countByKind.get(type) ?? 0) + 1);
  const eventCounts = Object.fromEntries(countByKind);
  const markers = eventsOn
    ? placeEvents(
        (events ?? []).filter((event) => kinds.has(event.type)),
        visible,
        x,
        MARGIN.left + plotW,
        nearest,
      )
    : [];
  const openMarker = markers.find((marker) => marker.id === openId) ?? null;
  const toggleKind = (/** @type {string} */ type) =>
    setKinds((current) => {
      const next = new Set(current);
      if (!next.delete(type)) next.add(type);
      return next;
    });

  /** @param {import('react').MouseEvent} event */
  function track(event) {
    if (!svgRef.current) return;
    const box = svgRef.current.getBoundingClientRect();
    const px = ((event.clientX - box.left) / box.width) * width;
    setHover(
      slotted
        ? Math.min(
            Math.max(Math.floor(((px - MARGIN.left) / plotW) * visible.length), 0),
            visible.length - 1,
          )
        : nearest(visible, t0 + ((px - MARGIN.left) / plotW) * (t1 - t0)),
    );
  }

  return (
    <section className="chart-card" aria-label={`${symbol} price chart`}>
      <PriceToolbar
        comparing={comparing}
        compare={compare}
        mode={mode}
        instrumentType={instrumentType}
        hourlyPeriod={hourlyPeriod}
        periods={periods}
        period={period}
        onMode={setMode}
        onPeriod={setPeriod}
        onPick={setCompare}
        onClear={() => setCompare(null)}
      />
      <PriceLegend
        name={name}
        symbol={symbol}
        gain={gain}
        comparing={comparing}
        compare={compare}
        compareGain={compareGain}
        current={current}
        average={comparing ? null : averagePrice}
        currency={currency}
      />
      {compareError && (
        <p className="login-error" role="alert">
          {compareError}
        </p>
      )}
      <div className="key-events-stage">
        <PriceSvg
          svgRef={svgRef}
          symbol={symbol}
          compareSymbol={compare?.symbol}
          mode={mode}
          period={period}
          width={width}
          height={height}
          plotHeight={plotHeight}
          geometry={geometry}
          visible={visible}
          compareVisible={compareVisible}
          comparing={comparing}
          candles={candles}
          current={current}
          average={averagePrice}
          hover={hover}
          shown={shown}
          eventsOn={eventsOn}
          markers={markers}
          openId={openId}
          onOpen={setOpenId}
          onTrack={track}
          onLeave={() => setHover(null)}
        />
        {openMarker && (
          <EventPopover
            marker={openMarker}
            position={Math.min(Math.max((openMarker.x / width) * 100, 18), 82)}
            onClose={() => setOpenId(null)}
          />
        )}
      </div>
      <PriceReadout
        shown={shown}
        symbol={symbol}
        comparing={comparing}
        compare={compare}
        compareShown={compareShown}
      />
      {(events?.length ?? 0) > 0 && (
        <div className="key-events-bar">
          <button
            type="button"
            className="key-events-toggle"
            aria-pressed={showEvents}
            onClick={() => setShowEvents((on) => !on)}
          >
            <BsCalendar2Event aria-hidden="true" /> Key events
          </button>
          {showEvents && <EventFilters counts={eventCounts} kinds={kinds} onToggle={toggleKind} />}
        </div>
      )}
      {eventsError && (
        <p className="login-error" role="alert">
          {eventsError}
        </p>
      )}
    </section>
  );
}
