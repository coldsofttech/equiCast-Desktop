import './Dashboard.css';
import { useEffect, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import config from '../../../../config/config.json';
import { listAccounts } from '../../../../api/accounts/index.js';
import { Icon } from '../../../../icons/Icon.jsx';
import { EmptyState } from '../../../../shared/components/EmptyState/EmptyState.jsx';
import { profitClass } from '../../../../utils/profit.js';
import { greeting } from '../../../../utils/time.js';

/**
 * @typedef {{ id: number, name: string, icon: string, account_type: string, value: number,
 *   profit: number, profit_pct: number, holdings_count: number, pies_count: number }} Account
 * @typedef {{ id: number, currency?: string, first_name?: string, last_name?: string, username?: string }} User
 */

const { defaultCurrency, mask, shortMask } = config.format;
const currencyDisplay = /** @type {'narrowSymbol'} */ (config.format.currencyDisplay);
const { accounts: accountsRoute } = config.dock.routes;

/** @param {{ user: User, balancesHidden?: boolean }} props */
export function Dashboard({ user, balancesHidden = false }) {
  const navigate = useNavigate();
  const currency = user.currency || defaultCurrency;
  const money = (/** @type {number} */ amount) =>
    new Intl.NumberFormat(undefined, { style: 'currency', currency, currencyDisplay }).format(
      amount,
    );
  const [accounts, setAccounts] = useState(/** @type {Account[]} */ ([]));
  const [loadError, setLoadError] = useState('');
  const [loaded, setLoaded] = useState(false);

  useEffect(() => {
    let current = true;
    listAccounts(user.id)
      .then((items) => {
        if (current) setAccounts(items);
      })
      .catch((err) => {
        if (current) setLoadError(err.message);
      })
      .finally(() => {
        if (current) setLoaded(true);
      });
    return () => {
      current = false;
    };
  }, [user.id]);

  const netWorth = balancesHidden
    ? mask
    : new Intl.NumberFormat(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 }).format(
        accounts.reduce((sum, account) => sum + account.value, 0),
      );
  return (
    <>
      <section className="hero" aria-labelledby="dashboard-title">
        <h2 id="dashboard-title" className="eyebrow">
          Dashboard
        </h2>
        <h1 className="greeting">
          {greeting()},{' '}
          {[user?.first_name, user?.last_name].filter(Boolean).join(' ') || user?.username}
        </h1>
        <p className="hero-figure">
          <span className="hero-currency">{currency}</span> {netWorth}
        </p>
        <p className="muted">Net worth across every account you&apos;re tracking.</p>
      </section>

      <div className="bento">
        <section className="bento-wide" aria-labelledby="accounts-title">
          <h2 id="accounts-title" className="section-title">
            <Link className="section-title-link" to={accountsRoute}>
              Accounts
            </Link>
          </h2>
          {loadError && (
            <p className="login-error" role="alert">
              {loadError}
            </p>
          )}
          {!loaded ? (
            <p className="muted" aria-busy="true">
              Loading accounts…
            </p>
          ) : accounts.length === 0 ? (
            <EmptyState
              title="No accounts yet"
              description="Create an account to start tracking pies and holdings against it."
              action="Create an account"
              onAction={() => navigate(accountsRoute, { state: { create: true } })}
            />
          ) : (
            <ul className="account-tiles">
              {accounts.map((account) => (
                <li key={account.id} className="account-tile">
                  <div className="account-tile-head">
                    <Icon name={account.icon} />
                    <Link className="account-card-link" to={`${accountsRoute}/${account.id}`}>
                      <strong>{account.name}</strong>
                    </Link>
                    <span className="chip">{account.account_type}</span>
                  </div>
                  <p className="account-tile-value">
                    {balancesHidden ? mask : money(account.value)}
                  </p>
                  <p className={profitClass(account.profit, 'account-tile-change muted')}>
                    {balancesHidden
                      ? shortMask
                      : `${account.profit < 0 ? '-' : '+'}${money(Math.abs(account.profit))} (${
                          account.profit < 0 ? '-' : '+'
                        }${Math.abs(account.profit_pct).toFixed(1)}%)`}
                  </p>
                  <p className="account-tile-counts muted">
                    {account.pies_count} {account.pies_count === 1 ? 'pie' : 'pies'} ·{' '}
                    {account.holdings_count} {account.holdings_count === 1 ? 'holding' : 'holdings'}
                  </p>
                </li>
              ))}
            </ul>
          )}
        </section>

        <section aria-labelledby="goals-title">
          <h2 id="goals-title" className="section-title">
            Goals
          </h2>
          <EmptyState
            title="No active goals"
            description="Set a goal and map accounts or pies to it to track progress toward it."
            action="Set a goal"
          />
        </section>
      </div>
    </>
  );
}
