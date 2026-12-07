import { BsBagDash, BsBagPlus, BsPencil, BsTrash } from 'react-icons/bs';
import { formatPrice } from '../../../utils/format.js';
import { needsRate } from './TransactionForm.jsx';

const HIDDEN = '••••••';

/** @param {string} date */
const day = (date) =>
  date.startsWith('0001') ? '—' : new Date(`${date}T00:00:00`).toLocaleDateString();

/**
 * The hover text of an edited trade: what it was before.
 * @param {import('./useTransactions.js').Transaction} trade
 * @param {string} currency
 */
function wasText(trade, currency) {
  const was = trade.original;
  if (!was) return 'Edited';
  const side = was.side === 'BUY' ? 'Buy' : 'Sell';
  return `Edited. Was: ${side} ${was.quantity} on ${day(was.trade_date)} at ${formatPrice(was.price, currency)}`;
}

/**
 * One trade: its type as a chip with an icon, its prices and value, and edit and delete buttons.
 * @param {object} props
 * @param {import('./useTransactions.js').Transaction} props.trade
 * @param {string} props.userCurrency
 * @param {boolean} props.showPie Whether the table has a pie column.
 * @param {boolean} [props.showTicker] Whether the table has a holding column.
 * @param {boolean} props.hidden Whether balances are hidden.
 * @param {() => void} props.onEdit
 * @param {() => void} props.onDelete
 */
export function TransactionRow({
  trade,
  userCurrency,
  showPie,
  showTicker = false,
  hidden,
  onEdit,
  onDelete,
}) {
  const buy = trade.side === 'BUY';
  const Icon = buy ? BsBagPlus : BsBagDash;
  const mask = (/** @type {string} */ text) => (hidden ? HIDDEN : text);
  const label = `${buy ? 'Buy' : 'Sell'}${showTicker ? ` ${trade.ticker}` : ''} ${day(trade.trade_date)}`;
  const rated = needsRate(trade.currency, userCurrency) && trade.fx_rate;
  return (
    <tr>
      <td>
        {day(trade.trade_date)}
        {trade.opening && (
          <small className="muted transaction-note" title="The position as it was when it was added">
            {' '}
            Opening balance
          </small>
        )}
        {trade.edited_at && (
          <small className="muted transaction-note" title={wasText(trade, trade.currency)}>
            {' '}
            Edited
          </small>
        )}
      </td>
      <td>
        <span className={`chip transaction-chip ${buy ? 'buy' : 'sell'}`}>
          <Icon aria-hidden="true" /> {buy ? 'Buy' : 'Sell'}
        </span>
      </td>
      {showTicker && <td>{trade.ticker}</td>}
      {showPie && <td>{trade.pie_id ? <span className="chip">{trade.pie_name}</span> : '—'}</td>}
      <td className="num">{mask(String(trade.quantity))}</td>
      <td className="num">{mask(String(trade.balance))}</td>
      <td className="num">{mask(formatPrice(trade.price, trade.currency || userCurrency))}</td>
      <td className="num">{rated ? trade.fx_rate : '—'}</td>
      <td className="num">{mask(formatPrice(trade.cost_price, userCurrency))}</td>
      <td className="num">
        {mask(formatPrice(trade.total_value, userCurrency))}
        {typeof trade.realised === 'number' && (
          <small
            className={`transaction-realised ${trade.realised < 0 ? 'loss' : 'gain'}`}
            title="Profit or loss realised by this sell, against the average cost"
          >
            {mask(`${trade.realised < 0 ? '' : '+'}${formatPrice(trade.realised, userCurrency)}`)}
          </small>
        )}
      </td>
      <td className="num transaction-actions">
        <button type="button" className="owned-shares-delete" aria-label={`Edit ${label}`} title="Edit" onClick={onEdit}>
          <BsPencil aria-hidden="true" />
        </button>
        <button type="button" className="owned-shares-delete" aria-label={`Delete ${label}`} title="Delete" onClick={onDelete}>
          <BsTrash aria-hidden="true" />
        </button>
      </td>
    </tr>
  );
}
