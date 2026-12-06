import './PieHeading.css';
import { Icon } from '../../../../icons/Icon.jsx';

/**
 * The pie's icon, name, how many holdings it has and its chips, with today's change and the
 * page actions on the right.
 *
 * @param {object} props
 * @param {import('react').Ref<HTMLDivElement>} props.headingRef
 * @param {{ name: string, description: string, icon: string }} props.pie
 * @param {string} props.accountName
 * @param {string} props.currency
 * @param {number} props.count Holdings the pie has.
 * @param {import('../../hooks/usePieSummary.js').PieSummary | null} props.summary
 * @param {boolean} props.hidden Whether balances are hidden.
 * @param {(amount: number) => string} props.money
 * @param {import('react').ReactNode} [props.actions]
 */
export function PieHeading({
  headingRef,
  pie,
  accountName,
  currency,
  count,
  summary,
  hidden,
  money,
  actions,
}) {
  const change = summary?.today_change ?? null;
  const pct = summary?.today_pct ?? null;
  const up = change !== null && change >= 0;
  const time = summary?.updated.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
  return (
    <div className="page-heading" ref={headingRef}>
      <div className="account-card-summary">
        <Icon name={pie.icon} size={72} />
        <div>
          <h2 className="eyebrow">Pie</h2>
          <h1 id="pie-title" className="page-title">
            {pie.name}
          </h1>
          <p className="muted">
            {count} {count === 1 ? 'holding' : 'holdings'}
            {pie.description && ` · ${pie.description}`}
          </p>
          <div className="pie-badges">
            {accountName && <span className="chip">{accountName}</span>}
            <span className="chip">{currency}</span>
          </div>
        </div>
      </div>
      <div className="pie-heading-side">
        {change !== null && (
          <div className="live-price" role="status" aria-label="Today's change">
            <span className="live-price-value">
              {hidden ? '••••••' : `${up ? '+' : '-'}${money(Math.abs(change))}`}
            </span>
            <div className="live-price-meta">
              {pct !== null && (
                <span className={up ? 'live-price-up' : 'live-price-down'}>
                  {up ? '▲' : '▼'} {Math.abs(pct).toFixed(2)}%
                </span>
              )}
              <span className="muted" aria-hidden="true">
                |
              </span>
              <span className="muted live-price-time">Today · Updated {time}</span>
            </div>
          </div>
        )}
        {actions}
      </div>
    </div>
  );
}
