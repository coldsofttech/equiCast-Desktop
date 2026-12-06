import { ImportCard } from '../../../settings/components/ImportCard/ImportCard.jsx';
import { TickerMappingsCard } from '../../../settings/components/TickerMappingsCard/TickerMappingsCard.jsx';

/**
 * Standalone page for importing positions from a CSV into one of the user's accounts.
 *
 * @param {{ user: { id: number } }} props
 */
export function Import({ user }) {
  return (
    <section className="profile" aria-labelledby="import-page-title">
      <h2 id="import-page-title" className="eyebrow">
        Import
      </h2>
      <h1 className="page-title">Import your positions</h1>
      <p className="muted">Bring your current holdings into an account from a CSV file.</p>
      <div className="settings-pair">
        <ImportCard user={user} />
      </div>
      <TickerMappingsCard user={user} />
    </section>
  );
}
