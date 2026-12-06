import { useEffect, useState } from 'react';
import { listAccounts } from '../../../../api/accounts/index.js';
import { ImportSourcePicker } from '../../../accounts/components/ImportSourceSelect/ImportSourceSelect.jsx';
import { useImportFile } from '../../../accounts/hooks/useImportFile.js';

const TEMPLATE = 'ticker,no_of_shares,average_price\nAAPL,10,150.25\nVOD.L,500,72.5\n';
const TRADES_TEMPLATE =
  'date,ticker,type,no_of_shares,price_native,external_id\n2024-01-15,AAPL,BUY,10,150.25,a1\n2024-03-02,AAPL,SELL,4,172.1,a2\n';

/**
 * Pick an account and a CSV, then hand the parsed preview to the review page.
 *
 * @param {{ user: { id: number } }} props
 */
export function ImportCard({ user }) {
  const { start, busy, error, pickerProps, inputProps } = useImportFile(user.id);
  const [accounts, setAccounts] = useState(/** @type {{ id: number, name: string }[]} */ ([]));
  const [accountId, setAccountId] = useState('');

  useEffect(() => {
    let current = true;
    listAccounts(user.id)
      .then((items) => {
        if (!current) return;
        setAccounts(items);
        setAccountId((chosen) => chosen || String(items[0]?.id ?? ''));
      })
      .catch(() => {});
    return () => {
      current = false;
    };
  }, [user.id]);

  return (
    <section className="profile-card" aria-labelledby="import-title">
      <h3 id="import-title" className="settings-danger-title">
        Import positions
      </h3>
      {accounts.length === 0 ? (
        <p className="muted">Add an account first, then import positions into it from a CSV.</p>
      ) : (
        <>
          <p className="muted">
            Choose a CSV with the columns <code>ticker</code>, <code>no_of_shares</code> and{' '}
            <code>average_price</code>.{' '}
            <a
              className="profile-link"
              href={`data:text/csv;charset=utf-8,${encodeURIComponent(TEMPLATE)}`}
              download="equicast-import-template.csv"
            >
              Download a template
            </a>
          </p>
          <p className="muted">
            Or import individual trades with <code>date</code>, <code>ticker</code>,{' '}
            <code>type</code> (BUY or SELL), <code>no_of_shares</code> and{' '}
            <code>price_native</code>; they are replayed in date order and trades you already
            imported are skipped.{' '}
            <a
              className="profile-link"
              href={`data:text/csv;charset=utf-8,${encodeURIComponent(TRADES_TEMPLATE)}`}
              download="equicast-trades-template.csv"
            >
              Download a trades template
            </a>
          </p>
          <label>
            Account
            <span className="login-field">
              <select value={accountId} onChange={(event) => setAccountId(event.target.value)}>
                {accounts.map((account) => (
                  <option key={account.id} value={account.id}>
                    {account.name}
                  </option>
                ))}
              </select>
            </span>
          </label>
          <ImportSourcePicker {...pickerProps} />
          <input {...inputProps} />
          {error && (
            <p className="login-error" role="alert">
              {error}
            </p>
          )}
          <div className="profile-actions">
            <button
              type="button"
              className="login-submit profile-save"
              disabled={busy}
              onClick={() => {
                const account = accounts.find((item) => String(item.id) === accountId);
                if (account) start(account);
              }}
            >
              Import…
            </button>
          </div>
        </>
      )}
    </section>
  );
}
