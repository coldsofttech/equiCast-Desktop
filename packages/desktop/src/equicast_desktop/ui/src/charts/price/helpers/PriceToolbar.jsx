import { BsX } from 'react-icons/bs';
import config from '../../../config/config.json';
import { CompareSearch } from './CompareSearch.jsx';

const { modes: MODES } = config.charts.price;

/**
 * The chart type and comparison controls, and the period buttons under them.
 * @param {object} props
 * @param {boolean} props.comparing Whether a comparison is plotted.
 * @param {{ name?: string, symbol: string } | null} [props.compare] The compared instrument.
 * @param {string} props.mode The selected chart type.
 * @param {string | null} [props.instrumentType] Type of the main instrument, to limit what can be compared.
 * @param {boolean} props.hourlyPeriod Whether the period is drawn from intraday bars, which cannot be compared.
 * @param {string[]} props.periods The periods to offer.
 * @param {string} props.period The selected period.
 * @param {(mode: string) => void} props.onMode Called with the chosen chart type.
 * @param {(period: string) => void} props.onPeriod Called with the chosen period.
 * @param {(item: any) => void} props.onPick Called with the instrument chosen to compare against.
 * @param {() => void} props.onClear Stops comparing.
 * @param {string[]} [props.modes] The chart types to offer.
 * @param {import('react').ReactNode} [props.comparePicker] Replaces the instrument search as what picks the comparison.
 */
export function PriceToolbar({
  comparing,
  compare,
  mode,
  instrumentType,
  hourlyPeriod,
  periods,
  period,
  onMode,
  onPeriod,
  onPick,
  onClear,
  modes = MODES,
  comparePicker = null,
}) {
  return (
    <>
      <div className="chart-toolbar">
        {comparing && compare ? (
          <span className="chart-chip">
            {compare.name || compare.symbol}
            <button
              type="button"
              aria-label={`Stop comparing with ${compare.symbol}`}
              onClick={onClear}
            >
              <BsX aria-hidden="true" />
            </button>
          </span>
        ) : (
          <>
            <div className="chart-modes" role="group" aria-label="Chart type">
              {modes.map((name) => (
                <button
                  key={name}
                  type="button"
                  aria-pressed={mode === name}
                  onClick={() => onMode(name)}
                >
                  {name}
                </button>
              ))}
            </div>
            {!hourlyPeriod &&
              (comparePicker ?? <CompareSearch instrumentType={instrumentType} onPick={onPick} />)}
          </>
        )}
      </div>
      <div className="chart-periods" role="group" aria-label="Time period">
        {periods.map((key) => (
          <button
            key={key}
            type="button"
            aria-pressed={period === key}
            onClick={() => onPeriod(key)}
          >
            {key}
          </button>
        ))}
      </div>
    </>
  );
}
