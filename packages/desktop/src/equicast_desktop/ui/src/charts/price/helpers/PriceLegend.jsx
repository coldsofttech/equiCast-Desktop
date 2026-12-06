import { formatPrice } from '../../../utils/format.js';
import { change, price } from './priceFormat.js';

/**
 * Names the plotted instruments with their change over the period, or the current price.
 * @param {object} props
 * @param {string} [props.name] Display name of the main instrument.
 * @param {string} props.symbol Symbol shown when there is no name.
 * @param {number} props.gain Fractional change of the main instrument over the period.
 * @param {boolean} props.comparing Whether a comparison is plotted.
 * @param {{ name?: string, symbol: string } | null} [props.compare] The compared instrument.
 * @param {number} [props.compareGain] Fractional change of the compared instrument.
 * @param {number} [props.current] Current price, shown when not comparing.
 * @param {number | null} [props.average] Average price paid, shown when not comparing.
 * @param {string} [props.currency] Currency the prices are quoted in; plain numbers when absent.
 * @param {boolean} [props.showCurrent] Whether to show the current figure.
 * @param {string} [props.currentLabel] What the current figure is called.
 * @param {number | null} [props.invested] What the position cost, shown as a dashed blue line when not comparing.
 */
export function PriceLegend({
  name,
  symbol,
  gain,
  comparing,
  compare,
  compareGain,
  current,
  average = null,
  currency,
  showCurrent = true,
  currentLabel = 'Current price',
  invested = null,
}) {
  const money = (/** @type {number} */ value) =>
    currency ? formatPrice(value, currency) : price(value);
  return (
    <p className="chart-legend">
      <span className="chart-dot chart-dot-main" />
      <strong>{name || symbol}</strong>
      <span className={gain >= 0 ? 'cagr-up-text' : 'cagr-down-text'}>{change(gain)}</span>
      {comparing && compare && compareGain !== undefined ? (
        <>
          <span className="muted">cumulative</span>
          <span className="chart-dot chart-dot-compare" />
          <strong>{compare.name || compare.symbol}</strong>
          <span className={compareGain >= 0 ? 'cagr-up-text' : 'cagr-down-text'}>
            {change(compareGain)}
          </span>
          <span className="muted">cumulative</span>
        </>
      ) : (
        showCurrent && (
          <span className="chart-current">
            <span className="chart-dash" /> {currentLabel}:{' '}
            <strong>{current === undefined ? '–' : money(current)}</strong>
          </span>
        )
      )}
      {!comparing && invested !== null && (
        <span className="chart-current">
          <span className="chart-dash chart-dash-invested" /> Invested: <strong>{money(invested)}</strong>
        </span>
      )}
      {!comparing && average !== null && (
        <span className="chart-current">
          <span className="chart-dash chart-dash-average" /> Average price:{' '}
          <strong>{money(average)}</strong>
        </span>
      )}
    </p>
  );
}
