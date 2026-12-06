import './ImportTransactions.css';
import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  listAccounts,
  listImportRunHoldings,
  listImportRunTrades,
  listImportRuns,
} from '../../../../api/accounts/index.js';
import { formatPrice } from '../../../../utils/format.js';
import '../../../screener/pages/Screener/Screener.css';
import '../../../screener/components/ScreenerResults/ScreenerTable.css';
import { EmptyState } from '../../../../shared/components/EmptyState/EmptyState.jsx';
import '../../../screener/components/ScreenerResults/ScreenerResults.css';
import { SortHeader } from '../../../screener/components/ScreenerResults/SortHeader.jsx';
import { useInstrumentDetails } from '../../hooks/useInstrumentDetails.js';
import { HoldingTable, TradeTable } from '../ImportTables/ImportTables.jsx';

const PAGE_SIZE = 10;
/** The sort key of each column, as the API names it. */
const COLUMNS = /** @type {const} */ ([
  ['created_at', 'Date'],
  ['account_id', 'Account'],
  ['holdings_count', 'Holdings', 'num'],
  ['trades_count', 'Transactions', 'num'],
  ['total_value', 'Total value', 'num'],
]);
const TABS = /** @type {const} */ (['holdings', 'trades']);

/**
 * @typedef {{ id: number, account_id: number, source: string, created_at: string,
 *   holdings_count: number, trades_count: number, total_value: number }} Run
 */

/**
 * One import's holdings and trades, fetched the first time each tab is opened.
 *
 * @param {{ userId: number, runId: number, currency: string }} props
 */
function RunDetail({ userId, runId, currency }) {
  const [tab, setTab] = useState(/** @type {'holdings' | 'trades'} */ ('holdings'));
  const [holdings, setHoldings] = useState(/** @type {any[] | null} */ (null));
  const [trades, setTrades] = useState(/** @type {any[] | null} */ (null));
  const [error, setError] = useState('');
  const details = useInstrumentDetails(
    [...(holdings ?? []), ...(trades ?? [])].map((row) => row.ticker),
  );

  useEffect(() => {
    if ((tab === 'holdings' ? holdings : trades) !== null) return;
    let live = true;
    const load = tab === 'holdings' ? listImportRunHoldings : listImportRunTrades;
    load(userId, runId)
      .then((rows) => live && (tab === 'holdings' ? setHoldings(rows) : setTrades(rows)))
      .catch((err) => live && setError(err.message));
    return () => {
      live = false;
    };
  }, [tab, userId, runId, holdings, trades]);

  const rows = tab === 'holdings' ? holdings : trades;
  return (
    <div className="import-accordion-panel">
      <div className="login-tabs" role="tablist" aria-label="Import details">
        {TABS.map((name) => (
          <button
            key={name}
            type="button"
            role="tab"
            aria-selected={tab === name}
            onClick={() => setTab(name)}
          >
            {name === 'holdings' ? 'Holdings' : 'Trades'}
          </button>
        ))}
      </div>
      {error && <p role="alert">{error}</p>}
      {!error && !rows && <p className="muted">Loading…</p>}
      {rows && rows.length === 0 && (
        <p className="muted">{tab === 'holdings' ? 'No holdings.' : 'No trades.'}</p>
      )}
      {rows && rows.length > 0 && tab === 'holdings' && (
        <HoldingTable holdings={rows} label="Holdings" currency={currency} details={details} />
      )}
      {rows && rows.length > 0 && tab === 'trades' && (
        <TradeTable
          trades={rows.map((trade, index) => ({
            ...trade,
            row_number: index,
            no_of_shares: trade.quantity,
            average_price: trade.cost_price ?? trade.price,
          }))}
          label="Trades"
          currency={currency}
          details={details}
        />
      )}
    </div>
  );
}

/**
 * A run's row, and below it, when open, its details.
 *
 * @param {{ run: Run, name: string, open: boolean, onToggle: () => void, userId: number,
 *   currency: string }} props
 */
function RunRow({ run, name, open, onToggle, userId, currency }) {
  return (
    <>
      <tr>
        <td>
          <button
            type="button"
            className="import-transactions-toggle"
            aria-expanded={open}
            onClick={onToggle}
          >
            <span aria-hidden="true">{open ? '▾' : '▸'}</span>{' '}
            {new Date(run.created_at).toLocaleString()}
          </button>
        </td>
        <td>
          <Link to={`/accounts/${run.account_id}`}>{name}</Link>
        </td>
        <td className="num">{run.holdings_count}</td>
        <td className="num">{run.trades_count}</td>
        <td className="num">{formatPrice(run.total_value, currency)}</td>
      </tr>
      {open && (
        <tr>
          <td colSpan={COLUMNS.length}>
            <RunDetail userId={userId} runId={run.id} currency={currency} />
          </td>
        </tr>
      )}
    </>
  );
}

/**
 * Every confirmed import, a page at a time; a row opens to its holdings and trades.
 *
 * @param {{ user: { id: number, currency?: string }, onImport: () => void }} props
 */
export function ImportTransactions({ user, onImport }) {
  const currency = user.currency ?? 'USD';
  const [runs, setRuns] = useState(/** @type {Run[]} */ ([]));
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(0);
  const [sort, setSort] = useState({ key: 'created_at', ascending: false });
  const [names, setNames] = useState(/** @type {Record<number, string> | null} */ (null));
  const [open, setOpen] = useState(/** @type {number | null} */ (null));
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    listAccounts(user.id)
      .then((accounts) => setNames(Object.fromEntries(accounts.map((a) => [a.id, a.name]))))
      .catch(() => setNames({}));
  }, [user.id]);

  useEffect(() => {
    let live = true;
    setLoading(true);
    listImportRuns(user.id, {
      sort: sort.key,
      descending: !sort.ascending,
      limit: PAGE_SIZE,
      offset: page * PAGE_SIZE,
    })
      .then((result) => {
        if (!live) return;
        setRuns(result.items);
        setTotal(result.total);
        setError('');
      })
      .catch((err) => live && setError(err.message))
      .finally(() => live && setLoading(false));
    return () => {
      live = false;
    };
  }, [user.id, sort, page]);

  /** @param {string} key */
  function sortBy(key) {
    setPage(0);
    setOpen(null);
    setSort((now) => ({ key, ascending: now.key === key ? !now.ascending : key === 'account_id' }));
  }

  const pages = Math.max(1, Math.ceil(total / PAGE_SIZE));
  if (error) return <p role="alert">{error}</p>;
  if (names === null || (loading && runs.length === 0)) return <p className="muted">Loading…</p>;
  if (!loading && total === 0) {
    return (
      <div className="import-transactions">
        <EmptyState
          title="No imports yet"
          description="Each file you import is listed here, with its holdings and trades."
          action="Import a file"
          onAction={onImport}
        />
      </div>
    );
  }
  return (
    <section className="import-transactions" aria-label="Imports">
      <div className="screener-table-wrap">
      <table className="screener-table import-table" aria-label="Imports">
        <thead>
          <tr>
            {COLUMNS.map(([id, title, align]) => (
              <SortHeader key={id} id={id} sort={sort} onSort={sortBy} align={align}>
                {title}
              </SortHeader>
            ))}
          </tr>
        </thead>
        <tbody>
          {runs.map((run) => (
            <RunRow
              key={run.id}
              run={run}
              name={names[run.account_id] ?? `Account ${run.account_id}`}
              open={open === run.id}
              onToggle={() => setOpen((now) => (now === run.id ? null : run.id))}
              userId={user.id}
              currency={currency}
            />
          ))}
        </tbody>
      </table>
      </div>
      {total > PAGE_SIZE && (
        <nav className="screener-pager" aria-label="Pages">
          <button type="button" disabled={page === 0} onClick={() => setPage(page - 1)}>
            Previous
          </button>
          <span className="muted">
            Page {page + 1} of {pages}
          </span>
          <button type="button" disabled={page + 1 >= pages} onClick={() => setPage(page + 1)}>
            Next
          </button>
        </nav>
      )}
    </section>
  );
}
