import { EventMarkers } from './KeyEvents.jsx';
import { dateLabel } from './priceSeries.js';
import { MARGIN, STRIP_HEIGHT } from './priceLayout.js';

/**
 * The plot itself: grid, axes, line, area or candles, the hover marker and the key-event strip.
 * @param {object} props
 * @param {import('react').Ref<SVGSVGElement>} props.svgRef Ref to the svg, used to map the pointer to a bar.
 * @param {string} props.symbol Symbol of the main instrument.
 * @param {string} [props.compareSymbol] Symbol of the compared instrument.
 * @param {string} props.mode Chart mode, such as `Area`, `Line` or `Candles`.
 * @param {string} props.period The selected period, such as `1M`.
 * @param {number} props.width Width of the viewBox.
 * @param {number} props.height Height of the viewBox, including the key-event strip.
 * @param {number} props.plotHeight Height of the plot without the key-event strip.
 * @param {ReturnType<typeof import('./priceGeometry.js').buildGeometry>} props.geometry Scales and paths.
 * @param {import('./priceSeries.js').Bar[]} props.visible Bars of the main instrument.
 * @param {import('./priceSeries.js').Bar[]} props.compareVisible Bars of the compared instrument.
 * @param {boolean} props.comparing Whether a comparison is plotted.
 * @param {boolean} props.candles Whether candles are drawn instead of a line.
 * @param {number | null} [props.current] Current price, drawn as a dashed line; none when null.
 * @param {number | null} [props.average] Average price paid, drawn as a dashed line.
 * @param {number | null | undefined} props.hover Index of the bar under the pointer, if any.
 * @param {import('./priceSeries.js').Bar} props.shown The bar the hover marker sits on.
 * @param {boolean} props.eventsOn Whether the key-event strip is shown.
 * @param {import('react').ComponentProps<typeof EventMarkers>['markers']} props.markers Key-event markers.
 * @param {import('react').ComponentProps<typeof EventMarkers>['openId']} props.openId Id of the open marker.
 * @param {import('react').ComponentProps<typeof EventMarkers>['onOpen']} props.onOpen Opens or closes a marker.
 * @param {import('react').MouseEventHandler<SVGSVGElement>} props.onTrack Follows the pointer over the plot.
 * @param {import('react').MouseEventHandler<SVGSVGElement>} props.onLeave Clears the hover when the pointer leaves.
 */
export function PriceSvg({
  svgRef,
  symbol,
  compareSymbol,
  mode,
  period,
  width,
  height,
  plotHeight,
  geometry,
  visible,
  compareVisible,
  comparing,
  candles,
  current = null,
  average = null,
  hover,
  shown,
  eventsOn,
  markers,
  openId,
  onOpen,
  onTrack,
  onLeave,
}) {
  const {
    base,
    compareBase,
    investedPath,
    value,
    min,
    max,
    t0,
    t1,
    plotH,
    x,
    y,
    path,
    spanDays,
    axis,
    yTicks,
    xTicks,
    step,
  } = geometry;

  return (
    <svg
      ref={svgRef}
      className="chart-svg"
      viewBox={`0 0 ${width} ${height}`}
      role="img"
      aria-label={`${symbol} ${mode.toLowerCase()} chart, ${period}`}
      onMouseMove={onTrack}
      onMouseLeave={onLeave}
    >
      <defs>
        <linearGradient id="chart-area" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stopColor="currentColor" stopOpacity="0.35" />
          <stop offset="100%" stopColor="currentColor" stopOpacity="0" />
        </linearGradient>
      </defs>
      {yTicks.map((tick, i) => (
        // Keyed by position so the row glides to its new height when the scale changes.
        <g key={i} className="chart-tick" style={{ transform: `translateY(${y(tick)}px)` }}>
          <line className="chart-grid" x1={MARGIN.left} x2={width - MARGIN.right} />
          <text className="chart-axis" x={MARGIN.left - 8} y={4} textAnchor="end">
            {axis(tick)}
          </text>
        </g>
      ))}
      {comparing && min < 0 && max > 0 && (
        <line
          className="chart-zero"
          x1={MARGIN.left}
          x2={width - MARGIN.right}
          y1={y(0)}
          y2={y(0)}
        />
      )}
      {xTicks.map((time, i) => (
        <text
          key={time}
          className="chart-axis"
          x={x(time)}
          y={plotHeight - 8}
          textAnchor={i === 0 ? 'start' : i === 4 ? 'end' : 'middle'}
        >
          {dateLabel(time, spanDays)}
        </text>
      ))}
      {!comparing && !candles && current !== null && (
        <line
          className="chart-current-line"
          x1={MARGIN.left}
          x2={width - MARGIN.right}
          style={{ transform: `translateY(${y(Math.min(Math.max(current, min), max))}px)` }}
        />
      )}
      {!comparing && average !== null && average >= min && average <= max && (
        <line
          className="chart-average-line"
          x1={MARGIN.left}
          x2={width - MARGIN.right}
          style={{ transform: `translateY(${y(average)}px)` }}
        />
      )}
      <g key={`${symbol}-${mode}-${compareSymbol ?? ''}`}>
        {/* Switching period only eases the new shape in, rather than replaying the draw-in. */}
        <g key={period} className="chart-switch">
          {mode === 'Area' && !comparing && (
            <path
              className="chart-area chart-fade"
              d={`${path(visible, base)} L${x(t1)} ${MARGIN.top + plotH} L${x(t0)} ${MARGIN.top + plotH} Z`}
            />
          )}
          {candles ? (
            <g className="chart-fade">
              {visible.map((bar) => {
                const top = y(Math.max(bar.open, bar.close));
                const cx = x(bar.time);
                return (
                  <g
                    key={bar.date}
                    className={bar.close >= bar.open ? 'chart-candle-up' : 'chart-candle-down'}
                  >
                    <line x1={cx} x2={cx} y1={y(bar.high)} y2={y(bar.low)} />
                    <rect
                      x={cx - step * 0.3}
                      width={step * 0.6}
                      y={top}
                      height={Math.max(y(Math.min(bar.open, bar.close)) - top, 1)}
                    />
                  </g>
                );
              })}
            </g>
          ) : (
            <path className="chart-line chart-reveal" d={path(visible, base)} />
          )}
          {investedPath && <path className="chart-invested-line" fill="none" d={investedPath} />}
          {compareVisible.length > 0 && (
            <path
              className="chart-line chart-line-compare chart-fade"
              d={path(compareVisible, compareBase)}
            />
          )}
        </g>
      </g>
      {hover != null && (
        <g className="chart-hover" pointerEvents="none">
          <line x1={x(shown.time)} x2={x(shown.time)} y1={MARGIN.top} y2={MARGIN.top + plotH} />
          <circle cx={x(shown.time)} cy={y(candles ? shown.close : value(shown, base))} r="4" />
        </g>
      )}
      {eventsOn && (
        <EventMarkers
          markers={markers}
          strip={plotHeight + STRIP_HEIGHT / 2}
          left={MARGIN.left}
          right={width - MARGIN.right}
          openId={openId}
          onOpen={onOpen}
        />
      )}
    </svg>
  );
}
