import '../PieHeading/PieHeading.css';
import { BsPencil, BsTrash, BsUpload } from 'react-icons/bs';
import { Icon } from '../../../../icons/Icon.jsx';

/**
 * The account's icon, name and chips, with today's change and the page actions on the right.
 *
 * @param {object} props
 * @param {import('react').Ref<HTMLDivElement>} props.headingRef
 * @param {{ name: string, description: string, icon: string, account_type: string, vendor: string }} props.account
 * @param {import('../../hooks/usePieSummary.js').PieSummary | null} props.summary
 * @param {boolean} props.hidden Whether balances are hidden.
 * @param {(amount: number) => string} props.money
 * @param {boolean} props.importing Whether an import is under way.
 * @param {() => void} props.onImport
 * @param {() => void} props.onDelete
 * @param {() => void} props.onEdit
 */
export function AccountHeading({
  headingRef,
  account,
  summary,
  hidden,
  money,
  importing,
  onImport,
  onDelete,
  onEdit,
}) {
  const change = summary?.today_change ?? null;
  const pct = summary?.today_pct ?? null;
  const up = change !== null && change >= 0;
  const time = summary?.updated.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
  return (
    <div className="page-heading" ref={headingRef}>
      <div className="account-card-summary">
        <Icon name={account.icon} size={72} />
        <div>
          <h2 className="eyebrow">Account</h2>
          <h1 id="account-title" className="page-title">
            {account.name}
          </h1>
          <span className="chip">{account.account_type}</span>
          {account.vendor && <span className="chip">{account.vendor}</span>}
          {account.description && <p className="muted">{account.description}</p>}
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
        <div className="account-actions">
          <button
            type="button"
            className="icon-button"
            aria-label="Import holdings"
            title="Import holdings"
            disabled={importing}
            onClick={onImport}
          >
            <BsUpload aria-hidden="true" />
          </button>
          <button
            type="button"
            className="icon-button icon-button-danger"
            aria-label="Delete account"
            title="Delete account"
            onClick={onDelete}
          >
            <BsTrash aria-hidden="true" />
          </button>
          <button
            type="button"
            className="icon-button"
            aria-label="Edit account"
            title="Edit account"
            onClick={onEdit}
          >
            <BsPencil aria-hidden="true" />
          </button>
        </div>
      </div>
    </div>
  );
}
