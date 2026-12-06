import './LivePrice.css';
import { formatPrice } from '../../../../utils/format.js';

/**
 * The latest price with its change since the previous close, and when it was fetched.
 * @param {object} props
 * @param {{ price: number, currency?: string, change_percent?: number | null, updated?: string } | null} [props.quote]
 * @param {boolean} [props.compact]
 */
export function LivePrice({ quote, compact = false }) {
  if (!quote) return null;
  const change = quote.change_percent;
  const up = change != null && change >= 0;
  const time = quote.updated
    ? new Date(quote.updated).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
    : '';
  return (
    <div className="live-price" role="status" aria-label="Live price">
      <span className="live-price-value">{formatPrice(quote.price, quote.currency)}</span>
      {(change != null || (time && !compact)) && (
        <div className="live-price-meta">
          {change != null && (
            <span className={up ? 'live-price-up' : 'live-price-down'}>
              {up ? '▲' : '▼'} {Math.abs(change * 100).toFixed(2)}%
            </span>
          )}
          {change != null && time && !compact && (
            <span className="muted" aria-hidden="true">
              |
            </span>
          )}
          {time && !compact && <span className="muted live-price-time">Updated {time}</span>}
        </div>
      )}
    </div>
  );
}
