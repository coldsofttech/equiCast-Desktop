import './Accounts.css';
import { useCallback, useEffect, useState } from 'react';
import { Link, useLocation } from 'react-router-dom';
import { profitClass } from '../../../../utils/profit.js';
import { createAccount, listAccounts } from '../../../../api/accounts/index.js';
import { AccountForm } from '../../components/AccountForm/AccountForm.jsx';
import { Icon } from '../../../../icons/Icon.jsx';
import { EmptyState } from '../../../../shared/components/EmptyState/EmptyState.jsx';
import { Spotlight } from '../../../../shared/components/Spotlight/Spotlight.jsx';
import { useRefreshTick } from '../../hooks/useRefreshTick.js';

/**
 * @typedef {{ id: number, name: string, description: string, icon: string, account_type: string, vendor: string,
 *   value: number, profit: number, profit_pct: number, holdings_count: number, unpriced_count: number }} Account
 */

/**
 * The user's investment accounts. New ones are added from a spotlight dialog.
 *
 * @param {object} props
 * @param {{ id: number, currency?: string, live_refresh_minutes?: number }} props.user
 * @param {boolean} [props.balancesHidden]
 */
export function Accounts({ user, balancesHidden = false }) {
  const location = useLocation();
  /** @param {number} amount */
  const money = (amount) =>
    new Intl.NumberFormat(undefined, {
      style: 'currency',
      currency: user.currency || 'GBP',
      currencyDisplay: 'narrowSymbol',
    }).format(amount);
  const [accounts, setAccounts] = useState(/** @type {Account[]} */ ([]));
  const [loadError, setLoadError] = useState('');
  const [drawerOpen, setDrawerOpen] = useState(Boolean(location.state?.create));
  const closeDrawer = useCallback(() => setDrawerOpen(false), []);
  const tick = useRefreshTick(
    user.live_refresh_minutes ?? 5,
    accounts.some((account) => account.unpriced_count > 0),
  );

  useEffect(() => {
    let current = true;
    listAccounts(user.id)
      .then((items) => {
        if (current) setAccounts(items);
      })
      .catch((err) => {
        if (current) setLoadError(err instanceof Error ? err.message : String(err));
      });
    return () => {
      current = false;
    };
  }, [user.id, tick]);

  return (
    <section className="profile" aria-labelledby="accounts-page-title">
      <h2 id="accounts-page-title" className="eyebrow">
        Accounts
      </h2>
      <div className="page-heading">
        <h1 className="page-title">Your accounts</h1>
        <button type="button" className="button-primary" onClick={() => setDrawerOpen(true)}>
          Create account
        </button>
      </div>
      <p className="muted">Track your ISAs, GIAs and pensions.</p>

      <div className="profile-card">
        {loadError && (
          <p className="login-error" role="alert">
            {loadError}
          </p>
        )}
        {accounts.length === 0 && !loadError ? (
          <EmptyState
            title="No accounts yet"
            description="Create an account to start tracking pies and holdings against it."
          />
        ) : (
          <ul className="account-list">
            {accounts.map((account) => {
              const sign = account.profit < 0 ? '-' : '+';
              return (
                <li key={account.id} className="account-card">
                  <div className="account-card-summary">
                    <Icon name={account.icon} />
                    <span>
                      <Link className="account-card-link" to={`/accounts/${account.id}`}>
                        <strong>{account.name}</strong>
                      </Link>{' '}
                      <span className="chip">{account.account_type}</span>
                      {account.vendor && (
                        <>
                          {' '}
                          <span className="chip">{account.vendor}</span>
                        </>
                      )}
                      {account.description && (
                        <span className="account-card-meta muted">{account.description}</span>
                      )}
                    </span>
                  </div>
                  <dl className="account-card-stats">
                    <div>
                      <dt>Total value</dt>
                      <dd>{balancesHidden ? '••••••' : money(account.value)}</dd>
                    </div>
                    <div>
                      <dt>Profit / loss</dt>
                      <dd className={profitClass(account.profit)}>
                        {balancesHidden ? '••••••' : `${sign}${money(Math.abs(account.profit))}`}
                      </dd>
                    </div>
                    <div>
                      <dt>Profit / loss %</dt>
                      <dd className={profitClass(account.profit)}>
                        {balancesHidden
                          ? '••••'
                          : `${sign}${Math.abs(account.profit_pct).toFixed(1)}%`}
                      </dd>
                    </div>
                    <div>
                      <dt>Pies</dt>
                      <dd>0</dd>
                    </div>
                    <div>
                      <dt>Holdings</dt>
                      <dd>{account.holdings_count}</dd>
                    </div>
                  </dl>
                </li>
              );
            })}
          </ul>
        )}
      </div>

      <Spotlight open={drawerOpen} label="Create account" onClose={closeDrawer}>
        <div className="spotlight-confirm">
          <h2>Create account</h2>
          <AccountForm
            submitLabel="Create account"
            onSubmit={async (details) => {
              const created = await createAccount(user.id, details);
              setAccounts((items) => [...items, created]);
              closeDrawer();
            }}
          />
        </div>
      </Spotlight>
    </section>
  );
}
