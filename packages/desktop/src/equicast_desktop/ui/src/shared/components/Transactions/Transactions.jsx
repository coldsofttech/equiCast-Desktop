import './Transactions.css';
import '../../../features/screener/components/ScreenerResults/ScreenerResults.css';
import { useState } from 'react';
import {
  addTransaction,
  changeTransaction,
  createHolding,
  deleteTransaction,
} from '../../../api/accounts/index.js';
import { Spotlight } from '../Spotlight/Spotlight.jsx';
import { TransactionFilter } from './TransactionFilter.jsx';
import { TransactionForm } from './TransactionForm.jsx';
import { TransactionHead } from './TransactionHead.jsx';
import { TransactionRow } from './TransactionRow.jsx';
import { PAGE_SIZE, useTransactions } from './useTransactions.js';

/**
 * The trades of a holding in the chosen account, or of every holding in an account or a pie when
 * `symbol` is left out, five at a time, with add, edit and delete.
 * @param {object} props
 * @param {number | undefined} props.userId
 * @param {number | undefined} props.accountId
 * @param {string} [props.symbol] The holding; leave out to list every holding.
 * @param {number} [props.pieId] Limits the list to this pie, and adds trades to it.
 * @param {{ symbol: string, currency?: string }[]} [props.choices] The holdings a trade can be added to, when there is no `symbol`.
 * @param {string[]} [props.held] The tickers the account already holds; a trade in any other one adds it as a holding.
 * @param {{ id: number, name: string }[]} [props.pies] Lets a trade added to an account go in one of its pies.
 * @param {string} props.currency The user's currency.
 * @param {string} [props.marketCurrency] The instrument's currency.
 * @param {boolean} [props.balancesHidden]
 * @param {() => void} props.onChanged Called after a trade changes the holding.
 */
export function Transactions({
  userId,
  accountId,
  symbol,
  pieId,
  choices,
  held = [],
  pies,
  currency,
  marketCurrency = '',
  balancesHidden = false,
  onChanged,
}) {
  const { items, total, error, loading, page, setPage, side, filterSide, sort, sortBy, reload } =
    useTransactions(userId, accountId, symbol, pieId);
  const [editing, setEditing] = useState(
    /** @type {import('./useTransactions.js').Transaction | 'new' | null} */ (null),
  );
  const [deleting, setDeleting] = useState(
    /** @type {import('./useTransactions.js').Transaction | null} */ (null),
  );
  const [deleteError, setDeleteError] = useState('');
  const [busy, setBusy] = useState(false);
  if (userId === undefined || accountId === undefined) return null;

  const pages = Math.max(1, Math.ceil(total / PAGE_SIZE));
  const showPie = !pieId && items.some((trade) => trade.pie_id !== 0);
  const showTicker = !symbol;
  const done = () => {
    setEditing(null);
    reload();
    onChanged();
  };
  /** @param {import('../../../api/accounts/transactions.js').TransactionValues} values */
  const save = async (values, picked, found) => {
    if (editing === 'new') {
      if (found && !held.some((ticker) => ticker.toUpperCase() === picked.toUpperCase())) {
        await createHolding(userId, accountId, {
          ticker: found.symbol,
          name: found.name,
          exchange: found.exchange,
          instrument_type: found.instrument_type,
          website: found.website,
        });
      }
      await addTransaction(userId, accountId, picked, pieId ? { ...values, pie_id: pieId } : values);
    } else if (editing) {
      await changeTransaction(userId, accountId, editing.ticker ?? picked, editing.id, values);
    }
    done();
  };
  const remove = async () => {
    if (!deleting) return;
    setBusy(true);
    try {
      await deleteTransaction(userId, accountId, deleting.ticker ?? symbol, deleting.id);
      setDeleting(null);
      setDeleteError('');
      reload();
      onChanged();
    } catch (err) {
      setDeleteError(err instanceof Error ? err.message : String(err));
    } finally {
      setBusy(false);
    }
  };
  const closeDelete = () => {
    setDeleting(null);
    setDeleteError('');
  };

  return (
    <section className="owned-shares transactions" aria-labelledby="transactions-title">
      <div className="stats-head">
        <h2 id="transactions-title" className="cagr-title">
          Transactions
        </h2>
        <button
          type="button"
          className="link-button stats-toggle"
          disabled={!symbol && !choices}
          onClick={() => setEditing('new')}
        >
          Add transaction
        </button>
      </div>
      <TransactionFilter side={side} onChange={filterSide} />
      {error && (
        <p className="login-error" role="alert">
          {error}
        </p>
      )}
      {!error && loading && items.length === 0 && <p className="muted">Loading…</p>}
      {!error && !loading && total === 0 && (
        <p className="muted">{side ? 'No transactions of this type.' : 'No transactions recorded.'}</p>
      )}
      {items.length > 0 && (
        <div className="owned-shares-scroll">
          <table className="owned-shares-table" aria-label="Transactions">
            <TransactionHead showPie={showPie} showTicker={showTicker} sort={sort} onSort={sortBy} />
            <tbody>
              {items.map((trade) => (
                <TransactionRow
                  key={trade.id}
                  trade={trade}
                  userCurrency={currency}
                  showPie={showPie}
                  showTicker={showTicker}
                  hidden={balancesHidden}
                  onEdit={() => setEditing(trade)}
                  onDelete={() => setDeleting(trade)}
                />
              ))}
            </tbody>
          </table>
        </div>
      )}
      {total > PAGE_SIZE && (
        <nav className="screener-pager" aria-label="Transaction pages">
          <button type="button" disabled={page === 1} onClick={() => setPage(page - 1)}>
            Previous
          </button>
          <span className="muted">
            Page {page} of {pages}
          </span>
          <button type="button" disabled={page >= pages} onClick={() => setPage(page + 1)}>
            Next
          </button>
        </nav>
      )}

      <Spotlight
        open={editing !== null}
        label={editing === 'new' ? 'Add transaction' : 'Edit transaction'}
        onClose={() => setEditing(null)}
      >
        <div className="spotlight-confirm">
          <h2>{editing === 'new' ? 'Add transaction' : 'Edit transaction'}</h2>
          {editing !== null && (
            <TransactionForm
              trade={editing === 'new' ? null : editing}
              symbol={symbol}
              choices={symbol ? undefined : choices}
              pies={symbol || pieId ? undefined : pies}
              currency={marketCurrency}
              userCurrency={currency}
              onSubmit={save}
            />
          )}
        </div>
      </Spotlight>
      <Spotlight open={deleting !== null} label="Delete transaction" onClose={closeDelete}>
        <div className="spotlight-confirm">
          <h2>Delete transaction</h2>
          <p>
            This removes the {deleting?.side === 'BUY' ? 'buy' : 'sell'} of{' '}
            <strong>
              {deleting?.quantity} {deleting?.ticker ?? symbol}
            </strong>{' '}
            and works out the holding again. A copy is kept for audit.
          </p>
          {deleteError && (
            <p className="login-error" role="alert">
              {deleteError}
            </p>
          )}
          <div className="profile-actions">
            <button type="button" className="settings-delete" disabled={busy} onClick={remove}>
              Delete transaction
            </button>
            <button type="button" className="button-outline" data-autofocus onClick={closeDelete}>
              Cancel
            </button>
          </div>
        </div>
      </Spotlight>
    </section>
  );
}
