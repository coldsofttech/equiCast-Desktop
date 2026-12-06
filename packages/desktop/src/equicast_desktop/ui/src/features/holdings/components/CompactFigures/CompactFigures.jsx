import './CompactFigures.css';
import { profitClass } from '../../../../utils/profit.js';
import { holdingSummary } from '../HoldingSummary/holdingSummary.js';

/**
 * The holding's figures for the frozen title bar: total value and profit or loss %, plus shares
 * and the profit or loss amount on wide windows.
 *
 * @param {object} props
 * @param {import('../OwnedShares/ownedShares.js').HoldingAccount} props.holding
 * @param {string} [props.currency] The user's currency.
 * @param {boolean} [props.balancesHidden]
 */
export function CompactFigures({ holding, currency = 'GBP', balancesHidden = false }) {
  const items = holdingSummary(holding, currency, balancesHidden);
  const find = (/** @type {string} */ label) => items.find((item) => item.label === label);
  const value = find('Total value');
  const shares = find('Shares');
  const profit = find('Profit / loss');
  if (!value || !shares || !profit) return null;
  const tone = (/** @type {string} */ base) => profitClass(profit.profit ?? 0, base);
  return (
    <dl className="compact-figures" aria-label="Position">
      <div className="compact-figure">
        <dt>Total value</dt>
        <dd>{value.value}</dd>
      </div>
      <div className="compact-figure compact-figure-wide">
        <dt>Shares</dt>
        <dd>{shares.value}</dd>
      </div>
      <div className="compact-figure compact-figure-wide">
        <dt>Profit / loss</dt>
        <dd className={tone('')}>{profit.value}</dd>
      </div>
      <div className="compact-figure">
        <dt>Profit / loss %</dt>
        <dd className={tone('')}>{profit.pct}</dd>
      </div>
    </dl>
  );
}
