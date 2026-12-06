import './ImportReview.css';
import { useEffect, useMemo, useState } from 'react';
import { BsSearch } from 'react-icons/bs';
import { Navigate, useLocation, useNavigate } from 'react-router-dom';
import { commitImport, remapImport } from '../../../../api/accounts/index.js';
import { getInstrument, getStats } from '../../../../api/instruments/instruments.js';
import { formatPrice } from '../../../../utils/format.js';
import {
  InstrumentIcon,
  TypeBadge,
} from '../../../../shared/components/InstrumentLabel/InstrumentLabel.jsx';
import '../../../screener/pages/Screener/Screener.css';
import '../../../screener/components/ScreenerResults/ScreenerTable.css';
import { SymbolSearch } from '../../../../shared/components/SymbolSearch/SymbolSearch.jsx';
import { SortHeader } from '../../../screener/components/ScreenerResults/SortHeader.jsx';

/**
 * @typedef {{ ticker: string, add_quantity: number, add_average_price: number, quantity: number,
 *   average_price: number, existing: boolean, currency?: string, fx_rate?: number,
 *   original_price?: number }} Position
 * @typedef {{ name: string, type: string, icon: string, currency: string }} Details
 * @typedef {{ row_number: number, ticker: string | null, reason: string }} InvalidRow
 * @typedef {{ row_number: number, trade_date: string, ticker: string, side: string,
 *   no_of_shares: number, price: number, currency: string | null, fx_rate?: number | null,
 *   fx_rate_date?: string | null, average_price?: number }} Trade
 * @typedef {{ source_ticker: string, isin: string | null, currency: string | null,
 *   symbol: string | null, match: string, candidates: string[], rows: number }} Instrument
 * @typedef {{ row_number: number, ticker: string, action: string }} CorporateAction
 */

/** Where an instrument's symbol came from, as a reader would say it. */
const NO_EDITS = JSON.stringify({ mappings: {}, destinations: {} });

const MATCH = {
  saved: 'Saved',
  isin: 'Found by ISIN',
  ticker: 'Guessed',
  manual: 'Chosen',
  none: 'Not found',
};

/**
 * The symbol of each file ticker, with a way to correct it: type one, or find it in the market.
 *
 * @param {{ instruments: Instrument[], symbols: Record<string, string>,
 *   onChange: (ticker: string, symbol: string) => void,
 *   pies: { id: number, name: string }[], destinations: Record<string, number>,
 *   onDestination: (ticker: string, pieId: number) => void }} props
 */
function InstrumentTable({ instruments, symbols, onChange, pies, destinations, onDestination }) {
  return (
    <>
      <table className="screener-table import-table" aria-label="Instruments">
        <thead>
          <tr>
            <th scope="col">In your file</th>
            <th scope="col" className="num">
              Rows
            </th>
            <th scope="col">Symbol</th>
            <th scope="col">Match</th>
            {pies.length > 0 && <th scope="col">Goes into</th>}
          </tr>
        </thead>
        <tbody>
          {instruments.map((item) => {
            const value = symbols[item.source_ticker] ?? item.symbol ?? '';
            return (
              <tr key={`${item.source_ticker}|${item.isin ?? ''}`}>
                <td>
                  <strong>{item.source_ticker}</strong>
                  {item.isin && <span className="muted"> {item.isin}</span>}
                </td>
                <td className="num">{item.rows}</td>
                <td>
                  <SymbolSearch
                    value={value}
                    onChange={(symbol) => onChange(item.source_ticker, symbol)}
                    label={`Symbol for ${item.source_ticker}`}
                    fallbackQuery={item.isin || item.source_ticker}
                    placeholder="Type a symbol, then press Enter"
                  />
                </td>
                <td>
                  <span className="chip">
                    {MATCH[/** @type {keyof typeof MATCH} */ (item.match)]}
                  </span>
                </td>
                {pies.length > 0 && (
                  <td>
                    <div className="login-field import-destination">
                      <select
                        aria-label={`Destination for ${item.source_ticker}`}
                        value={destinations[item.source_ticker] ?? 0}
                        onChange={(event) =>
                          onDestination(item.source_ticker, Number(event.target.value))
                        }
                      >
                        <option value={0}>The account</option>
                        {pies.map((pie) => (
                          <option key={pie.id} value={pie.id}>
                            {pie.name}
                          </option>
                        ))}
                      </select>
                    </div>
                  </td>
                )}
              </tr>
            );
          })}
        </tbody>
      </table>
    </>
  );
}

/**
 * A plain table of trades, in the order the API sends them (by date).
 *
 * @param {{ trades: Trade[], label: string, currency: string,
 *   details: Record<string, Details> }} props
 */
function TradeTable({ trades, label, currency, details }) {
  return (
    <table className="screener-table import-table" aria-label={label}>
      <thead>
        <tr>
          <th scope="col">Date</th>
          <th scope="col">Holding</th>
          <th scope="col">Type</th>
          <th scope="col">Side</th>
          <th scope="col" className="num">
            Shares
          </th>
          <th scope="col" className="num">
            Original price
          </th>
          <th scope="col" className="num">
            FX rate
          </th>
          <th scope="col" className="num">
            Average price
          </th>
        </tr>
      </thead>
      <tbody>
        {trades.map((trade) => (
          <tr key={trade.row_number}>
            <td>{trade.trade_date}</td>
            <td>
              <span className="instrument-name">
                <InstrumentIcon
                  url={details[trade.ticker]?.icon}
                  symbol={trade.ticker}
                  type={details[trade.ticker]?.type}
                />
                <strong>{trade.ticker}</strong>
                {details[trade.ticker]?.name && (
                  <span className="muted">{details[trade.ticker].name}</span>
                )}
              </span>
            </td>
            <td>
              <TypeBadge type={details[trade.ticker]?.type} />
            </td>
            <td>
              <span className="chip">{trade.side === 'SELL' ? 'Sell' : 'Buy'}</span>
            </td>
            <td className="num">{trade.no_of_shares}</td>
            <td className="num">{formatPrice(trade.price, trade.currency || currency)}</td>
            <td className="num" title={trade.fx_rate_date ? `Rate on ${trade.fx_rate_date}` : undefined}>
              {trade.fx_rate ?? '–'}
            </td>
            <td className="num">{formatPrice(trade.average_price ?? trade.price, currency)}</td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}

const STATUS = /** @type {const} */ ([
  ['all', 'All positions'],
  ['held', 'Already held in this account'],
  ['new', 'New to this account'],
]);
const SELECTION = /** @type {const} */ ([
  ['all', 'Ticked and unticked'],
  ['selected', 'Ticked only'],
  ['unselected', 'Unticked only'],
]);

/**
 * Sort rows by a key, ascending or descending.
 *
 * @template T
 * @param {T[]} rows
 * @param {(row: T) => string | number} key
 * @param {boolean} ascending
 */
function sorted(rows, key, ascending) {
  return [...rows].sort((a, b) => {
    const x = key(a);
    const y = key(b);
    const order =
      typeof x === 'number' && typeof y === 'number' ? x - y : `${x}`.localeCompare(`${y}`);
    return ascending ? order : -order;
  });
}

/**
 * Accordion section: a heading button that shows or hides its body.
 *
 * @param {{ id: string, title: string, count: number, open: boolean, onToggle: () => void,
 *   children: import('react').ReactNode }} props
 */
function Accordion({ id, title, count, open, onToggle, children }) {
  return (
    <section className="profile-card import-accordion">
      <h2 className="import-accordion-title">
        <button
          type="button"
          className="import-accordion-button"
          aria-expanded={open}
          aria-controls={`${id}-panel`}
          id={`${id}-button`}
          onClick={onToggle}
        >
          <span>
            {title} <span className="chip">{count}</span>
          </span>
          <span aria-hidden="true">{open ? '▾' : '▸'}</span>
        </button>
      </h2>
      {open && (
        <div
          className="import-accordion-panel"
          id={`${id}-panel`}
          role="region"
          aria-labelledby={`${id}-button`}
        >
          {children}
        </div>
      )}
    </section>
  );
}

/**
 * Full-width review of a parsed CSV import: positions that will be written and rows left out.
 *
 * @param {{ user: { id: number, currency?: string } }} props
 */
export function ImportReview({ user }) {
  const { state } = useLocation();
  const navigate = useNavigate();
  /** @typedef {{ import_id: string, source?: string, kind?: string,
   *   positions: Position[], trades?: Trade[], duplicates?: Trade[], invalid_rows: InvalidRow[],
   *   instruments?: Instrument[], skipped?: Record<string, number>,
   *   corporate_actions?: CorporateAction[], notes?: string[],
   *   already_imported?: string[] }} Preview */
  const first = /** @type {Preview | undefined} */ (state?.preview);
  // What the server last worked out: the first preview, then again after each symbol change.
  const [preview, setPreview] = useState(first);
  // The edits that preview already reflects, as JSON, so a change is only sent once.
  const [applied, setApplied] = useState(NO_EDITS);
  // The symbol typed for a file ticker; a ticker left out keeps the one the preview suggested.
  const [symbols, setSymbols] = useState(/** @type {Record<string, string>} */ ({}));
  // The pie chosen for a file ticker; a ticker left out goes into the account.
  const [pieChoices, setPieChoices] = useState(/** @type {Record<string, number>} */ ({}));
  const [instrumentsOpen, setInstrumentsOpen] = useState(true);
  const [skippedOpen, setSkippedOpen] = useState(false);
  const [chosen, setChosen] = useState(
    () => new Set((preview?.positions ?? []).map((item) => item.ticker)),
  );
  const [query, setQuery] = useState('');
  const [status, setStatus] = useState('all');
  const [selection, setSelection] = useState('all');
  const [sort, setSort] = useState({ key: 'ticker', ascending: true });
  const [errorSort, setErrorSort] = useState({ key: 'row', ascending: true });
  const [readyOpen, setReadyOpen] = useState(true);
  const [leftOutOpen, setLeftOutOpen] = useState(true);
  const [tradesOpen, setTradesOpen] = useState(false);
  const [duplicatesOpen, setDuplicatesOpen] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const suggested = first?.instruments ?? [];
  // Symbols the user typed that differ from the suggestion, by the ticker as the file gives it.
  /** @type {Record<string, string>} */
  const edits = {};
  for (const item of suggested) {
    const typed = (symbols[item.source_ticker] ?? '').trim().toUpperCase();
    if (typed && typed !== (item.symbol ?? '').toUpperCase()) edits[item.source_ticker] = typed;
  }
  // The pie of each symbol that goes into one, by the symbol it will be imported under.
  /** @type {Record<string, number>} */
  const where = {};
  for (const item of suggested) {
    const pieId = pieChoices[item.source_ticker];
    const symbol = (edits[item.source_ticker] ?? item.symbol ?? '').toUpperCase();
    if (pieId && symbol) where[symbol] = pieId;
  }
  const editsKey = JSON.stringify({ mappings: edits, destinations: where });
  const updating = editsKey !== applied;

  const positions = useMemo(() => preview?.positions ?? [], [preview]);
  const invalid = preview?.invalid_rows ?? [];
  const trades = useMemo(() => preview?.trades ?? [], [preview]);
  const duplicates = useMemo(() => preview?.duplicates ?? [], [preview]);
  const isTrades = preview?.kind === 'trades';
  const showRates = positions.some((item) => item.original_price > 0);
  const instruments = useMemo(() => preview?.instruments ?? [], [preview]);
  const skipped = Object.entries(preview?.skipped ?? {});
  const corporateActions = preview?.corporate_actions ?? [];
  const notes = preview?.notes ?? [];
  const alreadyImported = preview?.already_imported ?? [];
  // A file of market symbols needs no mapping, so the table only appears when there is something
  // to check: a broker's tickers, or a symbol that was saved or chosen.
  const pies = preview?.pies ?? [];
  const mapped =
    preview?.source === 'trading212' ||
    pies.length > 0 ||
    instruments.some((i) => i.match !== 'ticker');
  // Work the preview out again shortly after the last symbol change, so the positions and trades
  // follow the symbols. A position that newly appears is ticked; the others keep their state.
  useEffect(() => {
    if (editsKey === applied || !first) return undefined;
    let current = true;
    const timer = setTimeout(() => {
      const { mappings, destinations } = JSON.parse(editsKey);
      remapImport(user.id, first.import_id, mappings, destinations)
        .then((next) => {
          if (!current) return;
          const before = new Set(positions.map((item) => item.ticker));
          const after = new Set(next.positions.map((item) => item.ticker));
          setChosen((known) => {
            const kept = [...known].filter((ticker) => after.has(ticker));
            const added = [...after].filter((ticker) => !before.has(ticker));
            return new Set([...kept, ...added]);
          });
          setPreview(next);
          setApplied(editsKey);
          setError('');
        })
        .catch((err) => {
          if (current) setError(err instanceof Error ? err.message : String(err));
        });
    }, 400);
    return () => {
      current = false;
      clearTimeout(timer);
    };
  }, [editsKey, applied, first, positions, user.id]);

  const [details, setDetails] = useState(/** @type {Record<string, Details>} */ ({}));

  // The file only has tickers, so look up each one's name, type and icon; a miss leaves it bare.
  useEffect(() => {
    let current = true;
    const tickers = new Set([...positions, ...trades, ...duplicates].map((item) => item.ticker));
    for (const ticker of tickers) {
      Promise.allSettled([getInstrument(ticker), getStats(ticker)]).then(([found, stats]) => {
        if (!current) return;
        const info = found.status === 'fulfilled' ? found.value : {};
        setDetails((known) => ({
          ...known,
          [ticker]: {
            name: info.name ?? '',
            type: info.quote_type ?? '',
            icon: info.icon_url ?? '',
            currency: stats.status === 'fulfilled' ? (stats.value.currency ?? '') : '',
          },
        }));
      });
    }
    return () => {
      current = false;
    };
  }, [positions, trades, duplicates]);

  const visible = useMemo(() => {
    const needle = query.trim().toLowerCase();
    const rows = positions.filter(
      (item) =>
        (!needle ||
          item.ticker.toLowerCase().includes(needle) ||
          (details[item.ticker]?.name ?? '').toLowerCase().includes(needle)) &&
        (status === 'all' || (status === 'held') === item.existing) &&
        (selection === 'all' || (selection === 'selected') === chosen.has(item.ticker)),
    );
    const keys = {
      ticker: (/** @type {Position} */ item) => item.ticker,
      shares: (/** @type {Position} */ item) => item.quantity,
      price: (/** @type {Position} */ item) => item.average_price,
      type: (/** @type {Position} */ item) => details[item.ticker]?.type ?? '',
      status: (/** @type {Position} */ item) => Number(item.existing),
    };
    return sorted(rows, keys[/** @type {keyof typeof keys} */ (sort.key)], sort.ascending);
  }, [positions, details, query, status, selection, chosen, sort]);

  const visibleInvalid = useMemo(() => {
    const needle = query.trim().toLowerCase();
    const rows = invalid.filter(
      (row) => !needle || (row.ticker ?? '').toLowerCase().includes(needle),
    );
    const keys = {
      row: (/** @type {InvalidRow} */ row) => row.row_number,
      ticker: (/** @type {InvalidRow} */ row) => row.ticker ?? '',
      reason: (/** @type {InvalidRow} */ row) => row.reason,
    };
    return sorted(
      rows,
      keys[/** @type {keyof typeof keys} */ (errorSort.key)],
      errorSort.ascending,
    );
  }, [invalid, query, errorSort]);

  if (!preview) return <Navigate to="/import" replace />;

  /** @param {string} key */
  const sortBy = (key) =>
    setSort((current) => ({ key, ascending: current.key === key ? !current.ascending : true }));
  /** @param {string} key */
  const sortErrorsBy = (key) =>
    setErrorSort((current) => ({
      key,
      ascending: current.key === key ? !current.ascending : true,
    }));

  /** @param {string} ticker */
  function toggle(ticker) {
    setChosen((current) => {
      const next = new Set(current);
      if (!next.delete(ticker)) next.add(ticker);
      return next;
    });
  }

  function toggleVisible() {
    const every = visible.every((item) => chosen.has(item.ticker));
    setChosen((current) => {
      const next = new Set(current);
      for (const item of visible) {
        if (every) next.delete(item.ticker);
        else next.add(item.ticker);
      }
      return next;
    });
  }

  async function submit() {
    setError('');
    setBusy(true);
    try {
      const all = chosen.size === positions.length;
      await commitImport(user.id, preview?.import_id, all ? null : [...chosen], edits, where);
      // Replace the review in history so Back from the account does not return to a used import.
      navigate(`/accounts/${state.accountId}`, { replace: true });
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
    } finally {
      setBusy(false);
    }
  }

  const accountName = state?.accountName;
  const defaultCurrency = user.currency || 'GBP';

  return (
    <section className="profile" aria-labelledby="import-review-title">
      <div className="import-titlebar">
        <h2 id="import-review-title" className="import-titlebar-title">
          Import
        </h2>
        {accountName && <span className="chip">{accountName}</span>}
      </div>
      <div className="page-heading">
        <div>
          <h1 className="page-title">Review your import</h1>
          <p className="muted">
            {accountName ? `Into ${accountName}. ` : ''}
            {isTrades
              ? 'Trades are replayed in date order. Tick the holdings to bring in, then import.'
              : 'Tick the positions to bring in, then import.'}
          </p>
        </div>
        <button
          type="button"
          className="login-submit profile-save"
          disabled={busy || updating || chosen.size === 0}
          onClick={submit}
        >
          Import {chosen.size} {chosen.size === 1 ? 'position' : 'positions'}
        </button>
      </div>
      {error && (
        <p className="login-error" role="alert">
          {error}
        </p>
      )}
      {alreadyImported.length > 0 && (
        <p className="muted" role="note">
          {alreadyImported.length === 1
            ? 'One ticker of this file was'
            : 'Some tickers of this file were'}{' '}
          imported from it earlier and are left out: {alreadyImported.join(', ')}.
        </p>
      )}
      {notes.map((note) => (
        <p key={note} className="muted" role="note">
          {note}
        </p>
      ))}
      {corporateActions.length > 0 && (
        <p className="login-error" role="status">
          Your file has {corporateActions.length === 1 ? 'a corporate action' : 'corporate actions'}{' '}
          for {[...new Set(corporateActions.map((a) => a.ticker))].join(', ')} (
          {[...new Set(corporateActions.map((a) => a.action))].join(', ')}). They are not applied,
          so check the share count after importing.
        </p>
      )}

      <div className="screener-toolbar import-toolbar">
        <div className="login-field import-search">
          <BsSearch aria-hidden="true" />
          <input
            type="search"
            aria-label="Search by ticker or name"
            placeholder="Search by ticker or name"
            autoComplete="off"
            value={query}
            onChange={(event) => setQuery(event.target.value)}
          />
        </div>
        <label className="screener-field import-filter">
          <span>Holding</span>
          <span className="login-field">
            <select value={status} onChange={(event) => setStatus(event.target.value)}>
              {STATUS.map(([value, label]) => (
                <option key={value} value={value}>
                  {label}
                </option>
              ))}
            </select>
          </span>
        </label>
        <label className="screener-field import-filter">
          <span>Ticked for import</span>
          <span className="login-field">
            <select value={selection} onChange={(event) => setSelection(event.target.value)}>
              {SELECTION.map(([value, label]) => (
                <option key={value} value={value}>
                  {label}
                </option>
              ))}
            </select>
          </span>
        </label>
      </div>

      <Accordion
        id="import-ready"
        title="Ready to import"
        count={positions.length}
        open={readyOpen}
        onToggle={() => setReadyOpen((open) => !open)}
      >
        {visible.length === 0 ? (
          <p className="muted">No positions match these filters.</p>
        ) : (
          <table className="screener-table import-table import-table-ready">
            <thead>
              <tr>
                <th scope="col">
                  <input
                    type="checkbox"
                    aria-label="Select all shown"
                    checked={visible.every((item) => chosen.has(item.ticker))}
                    onChange={toggleVisible}
                  />
                </th>
                <SortHeader id="ticker" sort={sort} onSort={sortBy}>
                  Holding
                </SortHeader>
                <SortHeader id="type" sort={sort} onSort={sortBy}>
                  Type
                </SortHeader>
                <SortHeader id="status" sort={sort} onSort={sortBy}>
                  Status
                </SortHeader>
                <SortHeader id="shares" sort={sort} onSort={sortBy} align="num">
                  Shares
                </SortHeader>
                {showRates && (
                  <>
                    <th scope="col" className="num import-wide">
                      Original price
                    </th>
                    <th scope="col" className="num">
                      FX rate
                    </th>
                  </>
                )}
                <SortHeader id="price" sort={sort} onSort={sortBy} align="num">
                  Average price
                </SortHeader>
              </tr>
            </thead>
            <tbody>
              {visible.map((item) => (
                <tr key={item.ticker}>
                  <td>
                    <input
                      type="checkbox"
                      aria-label={`Import ${item.ticker}`}
                      checked={chosen.has(item.ticker)}
                      onChange={() => toggle(item.ticker)}
                    />
                  </td>
                  <td>
                    <span className="instrument-name">
                      <InstrumentIcon
                        url={details[item.ticker]?.icon}
                        symbol={item.ticker}
                        type={details[item.ticker]?.type}
                      />
                      <strong>{item.ticker}</strong>
                      {details[item.ticker]?.name && (
                        <span className="muted">{details[item.ticker].name}</span>
                      )}
                    </span>
                  </td>
                  <td>
                    <TypeBadge type={details[item.ticker]?.type} />
                  </td>
                  <td>
                    <span className="chip">{item.existing ? 'Held' : 'New'}</span>
                  </td>
                  <td className="num">{item.quantity}</td>
                  {showRates && (
                    <>
                      <td className="num import-wide">
                        {item.original_price
                          ? formatPrice(item.original_price, item.currency || defaultCurrency)
                          : '–'}
                      </td>
                      <td className="num">{item.original_price ? item.fx_rate : '–'}</td>
                    </>
                  )}
                  <td className="num">
                    {/* An import's average price is already in the default currency. */}
                    {formatPrice(item.average_price, defaultCurrency)}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </Accordion>

      {isTrades && (
        <Accordion
          id="import-trades"
          title="Trades to add"
          count={trades.length}
          open={tradesOpen}
          onToggle={() => setTradesOpen((open) => !open)}
        >
          {trades.length === 0 ? (
            <p className="muted">No new trades.</p>
          ) : (
            <TradeTable
              trades={trades}
              label="Trades to add"
              currency={defaultCurrency}
              details={details}
            />
          )}
        </Accordion>
      )}

      {isTrades && (
        <Accordion
          id="import-duplicates"
          title="Already imported"
          count={duplicates.length}
          open={duplicatesOpen}
          onToggle={() => setDuplicatesOpen((open) => !open)}
        >
          {duplicates.length === 0 ? (
            <p className="muted">No trades were already imported.</p>
          ) : (
            <TradeTable
              trades={duplicates}
              label="Already imported"
              currency={defaultCurrency}
              details={details}
            />
          )}
        </Accordion>
      )}

      {mapped && instruments.length > 0 && (
        <Accordion
          id="import-instruments"
          title="Instruments"
          count={instruments.length}
          open={instrumentsOpen}
          onToggle={() => setInstrumentsOpen((open) => !open)}
        >
          <p className="muted">
            Each ticker in your file is matched to a market symbol. Correct a wrong one or fill in a
            missing one; an instrument with no symbol is left out. Your choices are remembered for
            the next import. Pick a pie to import an instrument into it instead of the account; it
            starts at a 0% target, so set its target in the pie.
          </p>
          <InstrumentTable
            instruments={instruments}
            symbols={symbols}
            onChange={(ticker, symbol) => setSymbols((known) => ({ ...known, [ticker]: symbol }))}
            pies={pies}
            destinations={pieChoices}
            onDestination={(ticker, pieId) =>
              setPieChoices((known) => ({ ...known, [ticker]: pieId }))
            }
          />
        </Accordion>
      )}

      {skipped.length > 0 && (
        <Accordion
          id="import-skipped"
          title="Not trades"
          count={skipped.reduce((sum, [, rows]) => sum + rows, 0)}
          open={skippedOpen}
          onToggle={() => setSkippedOpen((open) => !open)}
        >
          <table className="screener-table import-table" aria-label="Rows that are not trades">
            <thead>
              <tr>
                <th scope="col">Action</th>
                <th scope="col" className="num">
                  Rows
                </th>
              </tr>
            </thead>
            <tbody>
              {skipped.map(([action, rows]) => (
                <tr key={action}>
                  <td>{action}</td>
                  <td className="num">{rows}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </Accordion>
      )}

      <Accordion
        id="import-left-out"
        title="Left out"
        count={invalid.length}
        open={leftOutOpen}
        onToggle={() => setLeftOutOpen((open) => !open)}
      >
        {visibleInvalid.length === 0 ? (
          <p className="muted">
            {invalid.length === 0 ? 'No rows were left out.' : 'No rows match.'}
          </p>
        ) : (
          <table className="screener-table import-table import-table-errors">
            <thead>
              <tr>
                <SortHeader id="row" sort={errorSort} onSort={sortErrorsBy}>
                  Row
                </SortHeader>
                <SortHeader id="ticker" sort={errorSort} onSort={sortErrorsBy}>
                  Ticker
                </SortHeader>
                <SortHeader id="reason" sort={errorSort} onSort={sortErrorsBy}>
                  Reason
                </SortHeader>
              </tr>
            </thead>
            <tbody>
              {visibleInvalid.map((row) => (
                <tr key={row.row_number}>
                  <td>{row.row_number}</td>
                  <td>{row.ticker ?? '—'}</td>
                  <td>{row.reason}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </Accordion>
    </section>
  );
}
