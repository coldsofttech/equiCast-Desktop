import { Link } from 'react-router-dom';
import { InstrumentIcon, TypeBadge } from '../InstrumentLabel/InstrumentLabel.jsx';

/**
 * One position as a card: the instrument, its quantity and its value. Used by an account's
 * holdings and by a pie's, which add their own lines under the figures.
 *
 * @param {object} props
 * @param {string} props.ticker
 * @param {string} [props.name]
 * @param {string} [props.instrumentType]
 * @param {string} [props.iconUrl]
 * @param {number} props.quantity
 * @param {import('react').ReactNode} [props.detail] Shown after the quantity, after a dot.
 * @param {string} props.value The value, already formatted or masked.
 * @param {import('react').ReactNode} props.children The lines shown under the value.
 */
export function HoldingCard({
  ticker,
  name = '',
  instrumentType = '',
  iconUrl = '',
  quantity,
  detail = null,
  value,
  children,
}) {
  return (
    <li className="profile-card holding-item holding-position">
      <span className="holding-main">
        <span className="instrument-name">
          <InstrumentIcon url={iconUrl} symbol={ticker} type={instrumentType} />
          <span className="muted holding-name">{name || ticker}</span>
          <TypeBadge type={instrumentType} />
        </span>
        <span className="muted">
          {quantity} {quantity === 1 ? 'share' : 'shares'} ·{' '}
          <Link
            className="holding-link"
            to={`/holdings/${encodeURIComponent(ticker)}`}
            aria-label={`${ticker} holding details`}
          >
            <strong>{ticker}</strong>
          </Link>
          {detail && <> · {detail}</>}
        </span>
      </span>
      <span className="holding-figures">
        <strong>{value}</strong>
        {children}
      </span>
    </li>
  );
}
