import { useEffect, useState } from 'react';
import { BsCheckLg, BsTrash } from 'react-icons/bs';
import { SymbolSearch } from '../../../../shared/components/SymbolSearch/SymbolSearch.jsx';
import {
  deleteTickerMapping,
  listTickerMappings,
  updateTickerMapping,
} from '../../../../api/ticker-mappings/index.js';

const PAGE_SIZE = 10;

/**
 * @typedef {{ id: number, source: string, source_ticker: string, isin: string, symbol: string,
 *   currency: string }} Mapping
 */

/**
 * One saved mapping: the broker's ticker, and the symbol it stands for, which can be changed.
 *
 * @param {{ mapping: Mapping, busy: boolean, onSave: (symbol: string) => void,
 *   onDelete: () => void }} props
 */
function MappingRow({ mapping, busy, onSave, onDelete }) {
  const [symbol, setSymbol] = useState(mapping.symbol);
  const changed = symbol.trim() !== '' && symbol.trim() !== mapping.symbol;

  return (
    <tr>
      <td>
        <strong>{mapping.source_ticker}</strong>
        {mapping.isin && <span className="muted"> {mapping.isin}</span>}
      </td>
      <td>
        <SymbolSearch
          value={symbol}
          onChange={setSymbol}
          label={`Symbol for ${mapping.source_ticker}`}
        />
      </td>
      <td>
        <div className="account-actions">
          <button
            type="button"
            className="icon-button"
            aria-label={`Save ${mapping.source_ticker}`}
            title="Save"
            disabled={busy || !changed}
            onClick={() => onSave(symbol.trim())}
          >
            <BsCheckLg aria-hidden="true" />
          </button>
          <button
            type="button"
            className="icon-button icon-button-danger"
            aria-label={`Delete ${mapping.source_ticker}`}
            title="Delete"
            disabled={busy}
            onClick={onDelete}
          >
            <BsTrash aria-hidden="true" />
          </button>
        </div>
      </td>
    </tr>
  );
}

/**
 * The market symbols saved for a broker's tickers, so a later import reuses them. Changing or
 * deleting one never touches holdings that were already imported.
 *
 * @param {{ user: { id: number } }} props
 */
export function TickerMappingsCard({ user }) {
  const [query, setQuery] = useState('');
  const [mappings, setMappings] = useState(/** @type {Mapping[] | null} */ (null));
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  const [page, setPage] = useState(0);
  const pages = Math.max(1, Math.ceil((mappings?.length ?? 0) / PAGE_SIZE));
  // A delete can leave the current page empty, so never show past the last one.
  const current = Math.min(page, pages - 1);

  useEffect(() => {
    let current = true;
    listTickerMappings(user.id, query.trim())
      .then((items) => current && setMappings(items))
      .catch((err) => current && setError(err instanceof Error ? err.message : String(err)));
    return () => {
      current = false;
    };
  }, [user.id, query]);

  /** @param {() => Promise<unknown>} action */
  async function run(action) {
    setError('');
    setBusy(true);
    try {
      await action();
      setMappings(await listTickerMappings(user.id, query.trim()));
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className="profile-card" aria-labelledby="ticker-mappings-title">
      <h3 id="ticker-mappings-title" className="settings-danger-title">
        Ticker mappings
      </h3>
      <p className="muted">
        When you import from a broker such as Trading 212, its tickers are matched to market symbols
        and remembered here. Changing or deleting one does not change holdings you have already
        imported.
      </p>
      <label>
        Search mappings
        <span className="login-field">
          <input
            type="search"
            placeholder="Ticker, ISIN or symbol"
            autoComplete="off"
            value={query}
            onChange={(event) => {
              setQuery(event.target.value);
              setPage(0);
            }}
          />
        </span>
      </label>
      {error && (
        <p className="login-error" role="alert">
          {error}
        </p>
      )}
      {mappings && mappings.length === 0 ? (
        <p className="muted">{query ? 'No mappings match.' : 'No mappings saved yet.'}</p>
      ) : (
        mappings && (
          <>
            <table className="screener-table import-table" aria-label="Ticker mappings">
              <thead>
                <tr>
                  <th scope="col">In your file</th>
                  <th scope="col">Symbol</th>
                  <th scope="col">Actions</th>
                </tr>
              </thead>
              <tbody>
                {mappings.slice(current * PAGE_SIZE, (current + 1) * PAGE_SIZE).map((mapping) => (
                  <MappingRow
                    key={`${mapping.id}|${mapping.symbol}`}
                    mapping={mapping}
                    busy={busy}
                    onSave={(symbol) =>
                      run(() => updateTickerMapping(user.id, mapping.id, symbol))
                    }
                    onDelete={() => run(() => deleteTickerMapping(user.id, mapping.id))}
                  />
                ))}
              </tbody>
            </table>
            {mappings.length > PAGE_SIZE && (
              <nav className="screener-pager" aria-label="Pages">
                <button type="button" disabled={current === 0} onClick={() => setPage(current - 1)}>
                  Previous
                </button>
                <span className="muted">
                  Page {current + 1} of {pages}
                </span>
                <button
                  type="button"
                  disabled={current + 1 >= pages}
                  onClick={() => setPage(current + 1)}
                >
                  Next
                </button>
              </nav>
            )}
          </>
        )
      )}
    </section>
  );
}
