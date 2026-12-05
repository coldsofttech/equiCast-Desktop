import { useState } from 'react';
import { commitImport, previewImport } from '../../../../api/accounts/index.js';

const SOURCE = 'average_price';
const TEMPLATE = 'ticker,no_of_shares,average_price\nAAPL,10,150.25\nVOD.L,500,72.5\n';

/**
 * @typedef {{ ticker: string, add_quantity: number, add_average_price: number, quantity: number,
 *   average_price: number, existing: boolean }} Position
 * @typedef {{ row_number: number, ticker: string | null, reason: string }} InvalidRow
 */

/**
 * Import positions from a CSV into one account: choose a file, review what it would do, then
 * import. It is mounted only while its drawer is open.
 *
 * @param {object} props
 * @param {number} props.userId
 * @param {number} props.accountId
 * @param {() => void} [props.onImported] Called after positions are written.
 */
export function ImportWizard({ userId, accountId, onImported }) {
  const [preview, setPreview] = useState(
    /** @type {{ import_id: string, positions: Position[], invalid_rows: InvalidRow[] } | null} */ (
      null
    ),
  );
  const [chosen, setChosen] = useState(/** @type {Set<string>} */ (new Set()));
  const [done, setDone] = useState(/** @type {Position[] | null} */ (null));
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);

  /** @param {import('react').ChangeEvent<HTMLInputElement>} event */
  async function choose(event) {
    const file = event.target.files?.[0];
    if (!file) return;
    setError('');
    setBusy(true);
    try {
      const result = await previewImport(userId, accountId, {
        source: SOURCE,
        content: await file.text(),
      });
      setPreview(result);
      setChosen(new Set(result.positions.map((/** @type {Position} */ item) => item.ticker)));
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
    } finally {
      setBusy(false);
    }
  }

  async function submit() {
    if (!preview) return;
    setError('');
    setBusy(true);
    try {
      const all = chosen.size === preview.positions.length;
      const result = await commitImport(userId, preview.import_id, all ? null : [...chosen]);
      setDone(result.positions);
      onImported?.();
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
    } finally {
      setBusy(false);
    }
  }

  /** @param {string} ticker */
  function toggle(ticker) {
    setChosen((current) => {
      const next = new Set(current);
      if (!next.delete(ticker)) next.add(ticker);
      return next;
    });
  }

  if (done) {
    return (
      <div className="drawer-form">
        <p role="status">
          Imported {done.length} {done.length === 1 ? 'position' : 'positions'}.
        </p>
      </div>
    );
  }

  return (
    <div className="drawer-form">
      {!preview ? (
        <>
          <p className="muted">
            Choose a CSV with the columns <code>ticker</code>, <code>no_of_shares</code> and{' '}
            <code>average_price</code>. Shares of a ticker you already hold are added to it at a
            combined average price.
          </p>
          <a
            className="profile-link"
            href={`data:text/csv;charset=utf-8,${encodeURIComponent(TEMPLATE)}`}
            download="equicast-import-template.csv"
          >
            Download a template
          </a>
          <label>
            CSV file
            <span className="login-field">
              <input type="file" accept=".csv,text/csv" disabled={busy} onChange={choose} />
            </span>
          </label>
        </>
      ) : (
        <>
          {preview.positions.length === 0 ? (
            <p className="muted">No usable rows in this file.</p>
          ) : (
            <table className="import-review">
              <caption className="muted">Positions after the import</caption>
              <thead>
                <tr>
                  <th scope="col">Import</th>
                  <th scope="col">Ticker</th>
                  <th scope="col">Shares</th>
                  <th scope="col">Average price</th>
                </tr>
              </thead>
              <tbody>
                {preview.positions.map((item) => (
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
                      {item.ticker}
                      {item.existing && <span className="chip">Held</span>}
                    </td>
                    <td>{item.quantity}</td>
                    <td>{Math.round(item.average_price * 1e4) / 1e4}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
          {preview.invalid_rows.length > 0 && (
            <div>
              <p className="muted">
                {preview.invalid_rows.length} {preview.invalid_rows.length === 1 ? 'row' : 'rows'}{' '}
                left out:
              </p>
              <ul>
                {preview.invalid_rows.map((row) => (
                  <li key={row.row_number}>
                    Row {row.row_number}
                    {row.ticker ? ` (${row.ticker})` : ''}: {row.reason}
                  </li>
                ))}
              </ul>
            </div>
          )}
        </>
      )}
      {error && (
        <p className="login-error" role="alert">
          {error}
        </p>
      )}
      {preview && (
        <div className="profile-actions">
          <button
            type="button"
            className="login-submit profile-save"
            disabled={busy || chosen.size === 0}
            onClick={submit}
          >
            Import {chosen.size} {chosen.size === 1 ? 'position' : 'positions'}
          </button>
        </div>
      )}
    </div>
  );
}
