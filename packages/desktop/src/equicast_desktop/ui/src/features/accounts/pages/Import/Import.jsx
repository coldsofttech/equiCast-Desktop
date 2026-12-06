import { useState } from 'react';
import { ImportCard } from '../../../settings/components/ImportCard/ImportCard.jsx';
import { TickerMappingsCard } from '../../../settings/components/TickerMappingsCard/TickerMappingsCard.jsx';
import { ImportTransactions } from '../../components/ImportTransactions/ImportTransactions.jsx';

const TABS = /** @type {const} */ (['import', 'transactions']);

/**
 * Standalone page for importing positions from a CSV into one of the user's accounts, and for
 * looking back at the imports already confirmed.
 *
 * @param {{ user: { id: number, currency?: string } }} props
 */
export function Import({ user }) {
  const [tab, setTab] = useState(/** @type {'import' | 'transactions'} */ ('import'));
  return (
    <section className="profile" aria-labelledby="import-page-title">
      <h2 id="import-page-title" className="eyebrow">
        Import
      </h2>
      <h1 className="page-title">Import your positions</h1>
      <p className="muted">Bring your current holdings into an account from a CSV file.</p>
      <div className="login-tabs" role="tablist" aria-label="Import">
        {TABS.map((name) => (
          <button
            key={name}
            type="button"
            role="tab"
            aria-selected={tab === name}
            onClick={() => setTab(name)}
          >
            {name === 'import' ? 'Import' : 'Transactions'}
          </button>
        ))}
      </div>
      {tab === 'import' ? (
        <>
          <div className="settings-pair">
            <ImportCard user={user} />
          </div>
          <TickerMappingsCard user={user} />
        </>
      ) : (
        <ImportTransactions user={user} onImport={() => setTab('import')} />
      )}
    </section>
  );
}
