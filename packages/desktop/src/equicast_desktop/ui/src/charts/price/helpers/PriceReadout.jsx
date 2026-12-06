import { price } from './priceFormat.js';

/**
 * The values under the pointer, or the latest bar when it is away from the chart.
 * @param {object} props
 * @param {{ date: string, open: number, high: number, low: number, close: number }} props.shown
 *   The bar to read out.
 * @param {string} props.symbol Symbol of the main instrument, shown when comparing.
 * @param {boolean} props.comparing Whether a comparison is plotted.
 * @param {{ symbol: string } | null} [props.compare] The compared instrument.
 * @param {{ close: number } | null} [props.compareShown] The compared instrument's bar to read out.
 * @param {(value: number) => string} [props.format] Formats a figure; plain numbers when absent.
 */
export function PriceReadout({ shown, symbol, comparing, compare, compareShown, format = price }) {
  return (
    <p className="chart-readout">
      <strong>{shown.date}</strong>
      {comparing ? (
        <>
          <span>
            {symbol} {format(shown.close)}
          </span>
          {compare && compareShown && (
            <span>
              {compare.symbol} {format(compareShown.close)}
            </span>
          )}
        </>
      ) : 'invested' in shown ? (
        <>
          <span>Value {format(shown.close)}</span>
          {shown.invested !== undefined && <span>Invested {format(shown.invested)}</span>}
        </>
      ) : (
        <>
          <span>O {price(shown.open)}</span>
          <span>H {price(shown.high)}</span>
          <span>L {price(shown.low)}</span>
          <span>C {price(shown.close)}</span>
        </>
      )}
    </p>
  );
}
