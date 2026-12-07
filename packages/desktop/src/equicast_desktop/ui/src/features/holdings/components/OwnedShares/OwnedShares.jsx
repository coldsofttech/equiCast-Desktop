import './OwnedShares.css';
import { useState } from 'react';
import { BsTrash } from 'react-icons/bs';
import { deleteHolding } from '../../../../api/accounts/index.js';
import { Spotlight } from '../../../../shared/components/Spotlight/Spotlight.jsx';
import { formatPrice } from '../../../../utils/format.js';
import { sortRows, totalsOf } from './ownedShares.js';
import { SortHead } from '../../../../shared/components/SortHead/SortHead.jsx';

const HIDDEN = '••••••';
const APPROXIMATE = "Worked out at today's exchange rate, not the rate when it was bought.";
const PIE_HINT = "Remove it from the pie's allocations instead.";

/**
 * Where the user holds a symbol, directly in an account or inside a pie. Hidden when nowhere.
 * It lists the chosen account only, until See all accounts is clicked.
 * @param {{ userId: number | undefined, symbol: string, rows: import('./ownedShares.js').OwnedRow[], onRemoved: () => void, accountId?: number, currency?: string, balancesHidden?: boolean }} props
 */
export function OwnedShares({
  userId,
  symbol,
  rows: all,
  onRemoved,
  accountId,
  currency = 'GBP',
  balancesHidden = false,
}) {
  const [showAll, setShowAll] = useState(false);
  const [sort, setSort] = useState({ key: 'value', ascending: false });
  const [target, setTarget] = useState(
    /** @type {import('./ownedShares.js').OwnedRow | null} */ (null),
  );
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');

  const ofAccount = accountId === undefined ? all : all.filter((row) => row.accountId === accountId);
  const rows = showAll || ofAccount.length === 0 ? all : ofAccount;
  const hasOthers = ofAccount.length > 0 && ofAccount.length < all.length;
  if (all.length === 0 && !target) return null;
  const show = (/** @type {string} */ text) => (balancesHidden ? HIDDEN : text);
  const money = (/** @type {number} */ amount, code = currency) => show(formatPrice(amount, code));
  const signed = (/** @type {number} */ amount) =>
    show(`${amount > 0 ? '+' : amount < 0 ? '-' : ''}${formatPrice(Math.abs(amount), currency)}`);
  const pct = (/** @type {number} */ value) =>
    balancesHidden ? '••••' : `${Math.abs(value).toFixed(1)}%`;
  const tone = (/** @type {number} */ value) => (value > 0 ? 'gain' : value < 0 ? 'loss' : '');
  const onSort = (/** @type {string} */ key) =>
    setSort((was) =>
      was.key === key ? { key, ascending: !was.ascending } : { key, ascending: key === 'source' },
    );
  const totals = totalsOf(rows);
  const close = () => {
    setTarget(null);
    setError('');
  };
  const remove = async () => {
    if (!target || userId === undefined) return;
    setBusy(true);
    try {
      await deleteHolding(userId, target.accountId, symbol);
      close();
      onRemoved();
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
    } finally {
      setBusy(false);
    }
  };
  const head = { sort, onSort };

  return (
    <section className="owned-shares" aria-labelledby="owned-shares-title">
      <div className="stats-head">
        <h2 id="owned-shares-title" className="cagr-title">
          Owned shares
        </h2>
        {hasOthers && (
          <button type="button" className="link-button stats-toggle" onClick={() => setShowAll((was) => !was)}>
            {showAll ? 'Show selected account' : 'See all accounts'}
          </button>
        )}
      </div>
      <div className="owned-shares-scroll">
        <table className="owned-shares-table">
          <thead>
            <tr>
              <SortHead id="source" {...head}>
                Account / pie
              </SortHead>
              <SortHead id="quantity" numeric {...head}>
                Shares
              </SortHead>
              <SortHead id="listing" numeric {...head}>
                Avg price (market)
              </SortHead>
              <SortHead id="average" numeric {...head}>
                Avg price
              </SortHead>
              <SortHead id="invested" numeric {...head}>
                Invested
              </SortHead>
              <SortHead id="value" numeric {...head}>
                Value
              </SortHead>
              <SortHead id="profit" numeric {...head}>
                Profit / loss
              </SortHead>
              <th aria-label="Remove" />
            </tr>
          </thead>
          <tbody>
            {sortRows(rows, sort).map((row) => (
              <tr key={row.key}>
                <td>
                  <span className="chip account-chip">{row.accountName}</span>
                  {row.pieId !== null && <span className="chip">{row.pieName}</span>}
                </td>
                <td className="num">{show(String(row.quantity))}</td>
                <td className="num" title={row.approximate ? APPROXIMATE : undefined}>
                  {money(row.listingAveragePrice ?? row.averagePrice, row.listingCurrency || currency)}
                </td>
                <td className="num">{money(row.averagePrice)}</td>
                <td className="num">{money(row.invested)}</td>
                <td className="num">{money(row.value)}</td>
                <td className={`num ${tone(row.profit)}`}>
                  {signed(row.profit)} <small>{pct(row.profitPct)}</small>
                </td>
                <td className="num">
                  <button
                    type="button"
                    className="owned-shares-delete"
                    aria-label={`Remove from ${row.pieName || row.accountName}`}
                    title={row.pieId === null ? 'Remove from this account' : PIE_HINT}
                    disabled={row.pieId !== null}
                    onClick={() => setTarget(row)}
                  >
                    <BsTrash aria-hidden="true" />
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
          {rows.length > 1 && (
            <tfoot>
              <tr>
                <th scope="row">Total</th>
                <td className="num">{show(String(totals.quantity))}</td>
                <td />
                <td className="num">{money(totals.averagePrice)}</td>
                <td className="num">{money(totals.invested)}</td>
                <td className="num">{money(totals.value)}</td>
                <td className={`num ${tone(totals.profit)}`}>
                  {signed(totals.profit)} <small>{pct(totals.profitPct)}</small>
                </td>
                <td />
              </tr>
            </tfoot>
          )}
        </table>
      </div>

      <Spotlight open={Boolean(target)} label="Remove holding" onClose={close}>
        <div className="spotlight-confirm">
          <h2>Remove holding</h2>
          <p>
            This will permanently remove <strong>{symbol}</strong> and all its transactions from{' '}
            <strong>{target?.accountName}</strong>. This action cannot be undone.
          </p>
          {error && (
            <p className="login-error" role="alert">
              {error}
            </p>
          )}
          <div className="profile-actions">
            <button type="button" className="settings-delete" disabled={busy} onClick={remove}>
              Remove holding
            </button>
            <button type="button" className="button-outline" data-autofocus onClick={close}>
              Cancel
            </button>
          </div>
        </div>
      </Spotlight>
    </section>
  );
}
