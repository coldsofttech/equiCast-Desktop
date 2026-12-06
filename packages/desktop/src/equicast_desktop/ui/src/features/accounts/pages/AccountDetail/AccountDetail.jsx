import './AccountDetail.css';
import { useCallback, useEffect, useState } from 'react';
import { BsPencil, BsPlusLg, BsTrash, BsUpload } from 'react-icons/bs';
import { Link, useNavigate, useParams } from 'react-router-dom';
import {
  createHolding,
  createPie,
  getAccount,
  listHoldings,
  listPies,
  removeAccount,
  updateAccount,
} from '../../../../api/accounts/index.js';
import { AccountForm } from '../../components/AccountForm/AccountForm.jsx';
import { Icon } from '../../../../icons/Icon.jsx';
import { Drawer } from '../../../../shared/components/Drawer/Drawer.jsx';
import { EmptyState } from '../../../../shared/components/EmptyState/EmptyState.jsx';
import { HoldingSearch } from '../../../../shared/components/HoldingSearch/HoldingSearch.jsx';
import { HoldingCard } from '../../../../shared/components/HoldingCard/HoldingCard.jsx';
import { ImportSourcePicker } from '../../components/ImportSourceSelect/ImportSourceSelect.jsx';
import { useImportFile } from '../../hooks/useImportFile.js';
import { PieForm } from '../../components/PieForm/PieForm.jsx';
import { Spotlight } from '../../../../shared/components/Spotlight/Spotlight.jsx';

/**
 * @typedef {{ id: number, name: string, description: string, icon: string, account_type: string, vendor: string }} Account
 * @typedef {{ id: number, name: string, description: string, icon: string }} Pie
 * @typedef {{ id: number, ticker: string, name: string, instrument_type: string, icon_url: string,
 *   quantity: number, average_price: number }} Holding
 */

/**
 * One investment account: its totals, its pies and holdings, and where to edit or delete it.
 *
 * @param {object} props
 * @param {{ id: number, currency?: string }} props.user
 * @param {boolean} [props.balancesHidden]
 */
export function AccountDetail({ user, balancesHidden = false }) {
  const accountId = Number(useParams().accountId);
  const navigate = useNavigate();
  /** @param {number} amount */
  const money = (amount) =>
    new Intl.NumberFormat(undefined, {
      style: 'currency',
      currency: user.currency || 'GBP',
      currencyDisplay: 'narrowSymbol',
    }).format(amount);
  const [account, setAccount] = useState(/** @type {Account | null} */ (null));
  const [loadError, setLoadError] = useState('');
  const [editing, setEditing] = useState(false);
  const [confirming, setConfirming] = useState(false);
  const [deleteError, setDeleteError] = useState('');
  const [busy, setBusy] = useState(false);
  const [holdings, setHoldings] = useState(/** @type {Holding[]} */ ([]));
  const [addingHolding, setAddingHolding] = useState(false);
  const importFile = useImportFile(user.id);
  const [pies, setPies] = useState(/** @type {Pie[]} */ ([]));
  const [addingPie, setAddingPie] = useState(false);
  const closeEditor = useCallback(() => setEditing(false), []);
  const closePieForm = useCallback(() => setAddingPie(false), []);
  const closeHoldingForm = useCallback(() => setAddingHolding(false), []);
  const closeConfirm = useCallback(() => {
    setConfirming(false);
    setDeleteError('');
  }, []);

  // Start from a blank page when the route points at another account.
  const loadKey = `${user.id}/${accountId}`;
  const [shownKey, setShownKey] = useState(loadKey);
  if (shownKey !== loadKey) {
    setShownKey(loadKey);
    setAccount(null);
    setHoldings([]);
    setPies([]);
    setLoadError('');
  }

  useEffect(() => {
    let current = true;
    Promise.all([
      getAccount(user.id, accountId),
      listHoldings(user.id, accountId),
      listPies(user.id, accountId),
    ])
      .then(([item, items, pieItems]) => {
        if (!current) return;
        setAccount(item);
        setHoldings(items);
        setPies(pieItems);
      })
      .catch((err) => {
        if (current) setLoadError(err instanceof Error ? err.message : String(err));
      });
    return () => {
      current = false;
    };
  }, [user.id, accountId]);

  async function remove() {
    if (!account) return;
    setDeleteError('');
    setBusy(true);
    try {
      await removeAccount(user.id, account.id);
      navigate('/accounts', { replace: true });
    } catch (err) {
      setDeleteError(err instanceof Error ? err.message : String(err));
      setBusy(false);
    }
  }

  if (loadError) {
    return (
      <section className="profile">
        <p className="login-error" role="alert">
          {loadError}
        </p>
        <Link to="/accounts">Back to accounts</Link>
      </section>
    );
  }
  if (!account) return <section className="profile" aria-busy="true" />;

  const hidden = '••••••';
  return (
    <section className="profile" aria-labelledby="account-title">
      <div className="page-heading">
        <div className="account-card-summary">
          <Icon name={account.icon} size={72} />
          <div>
            <h2 className="eyebrow">Account</h2>
            <h1 id="account-title" className="page-title">
              {account.name}
            </h1>
            <span className="chip">{account.account_type}</span>
            {account.vendor && <span className="chip">{account.vendor}</span>}
            {account.description && <p className="muted">{account.description}</p>}
          </div>
        </div>
        <div className="account-actions">
          <button
            type="button"
            className="icon-button"
            aria-label="Import holdings"
            title="Import holdings"
            disabled={importFile.busy}
            onClick={() => importFile.start(account)}
          >
            <BsUpload aria-hidden="true" />
          </button>
          <button
            type="button"
            className="icon-button icon-button-danger"
            aria-label="Delete account"
            title="Delete account"
            onClick={() => setConfirming(true)}
          >
            <BsTrash aria-hidden="true" />
          </button>
          <button
            type="button"
            className="icon-button"
            aria-label="Edit account"
            title="Edit account"
            onClick={() => setEditing(true)}
          >
            <BsPencil aria-hidden="true" />
          </button>
        </div>
      </div>

      {importFile.error && (
        <p className="login-error" role="alert">
          {importFile.error}
        </p>
      )}

      <dl className="account-summary">
        <div className="profile-card">
          <dt>Value</dt>
          <dd className="account-summary-value">{balancesHidden ? hidden : money(0)}</dd>
          <dd className="muted">Invested {balancesHidden ? hidden : money(0)}</dd>
        </div>
        <div className="profile-card">
          <dt>Profit / loss</dt>
          <dd className="account-summary-value">{balancesHidden ? hidden : `+${money(0)}`}</dd>
          <dd className="muted">{balancesHidden ? '••••' : '+0.0%'}</dd>
        </div>
        <div className="profile-card">
          <dt>Income / dividends</dt>
          <dd className="account-summary-value">{balancesHidden ? hidden : money(0)}</dd>
        </div>
      </dl>

      <div className="account-sections">
        <section aria-labelledby="pies-title">
          <div className="account-section-heading">
            <h2 id="pies-title" className="account-section-title">
              Pies
            </h2>
            <button
              type="button"
              className="button-outline account-add"
              aria-label="Add Pie"
              title="Add Pie"
              onClick={() => setAddingPie(true)}
            >
              <BsPlusLg aria-hidden="true" />
            </button>
          </div>
          {pies.length === 0 ? (
            <div className="profile-card">
              <EmptyState
                title="No pies yet"
                description="A pie holds a 100%-allocated slice of this account across one or more tickers."
              />
            </div>
          ) : (
            <ul className="holding-list">
              {pies.map((pie) => (
                <li
                  key={pie.id}
                  className="profile-card holding-item holding-position"
                  title={pie.description || undefined}
                >
                  <span className="holding-main">
                    <span className="instrument-name">
                      <Icon name={pie.icon} />
                      <Link className="holding-link" to={`/accounts/${account.id}/pies/${pie.id}`}>
                        <strong>{pie.name}</strong>
                      </Link>
                    </span>
                    {/* Pies cannot hold tickers yet, so every pie is empty and worth nothing. */}
                    <span className="muted">0 holdings</span>
                  </span>
                  <span className="holding-figures">
                    <strong>{balancesHidden ? hidden : money(0)}</strong>
                    <span className="muted">
                      {balancesHidden ? '••••' : `+${money(0)} (+0.0%)`}
                    </span>
                  </span>
                </li>
              ))}
            </ul>
          )}
        </section>
        <section aria-labelledby="holdings-title">
          <div className="account-section-heading">
            <h2 id="holdings-title" className="account-section-title">
              Holdings
            </h2>
            <button
              type="button"
              className="button-outline account-add"
              aria-label="Add Holding"
              title="Add Holding"
              onClick={() => setAddingHolding(true)}
            >
              <BsPlusLg aria-hidden="true" />
            </button>
          </div>
          {holdings.length === 0 ? (
            <div className="profile-card">
              <EmptyState
                title="No direct holdings"
                description="Holdings added straight to this account (not inside a pie) will show up here."
              />
            </div>
          ) : (
            <ul className="holding-list">
              {holdings.map((holding) => {
                // There are no live prices yet, so a holding is valued at what it cost.
                const value = holding.quantity * holding.average_price;
                return (
                  <HoldingCard
                    key={holding.id}
                    ticker={holding.ticker}
                    name={holding.name}
                    instrumentType={holding.instrument_type}
                    iconUrl={holding.icon_url}
                    quantity={holding.quantity}
                    value={balancesHidden ? hidden : money(value)}
                  >
                    <span className="muted">
                      {balancesHidden ? '••••' : `+${money(0)} (+0.0%)`}
                    </span>
                  </HoldingCard>
                );
              })}
            </ul>
          )}
        </section>
      </div>

      <Drawer open={editing} title="Edit account" onClose={closeEditor}>
        <AccountForm
          account={account}
          submitLabel="Save changes"
          onSubmit={async (details) => {
            setAccount(await updateAccount(user.id, account.id, details));
            closeEditor();
          }}
        />
      </Drawer>

      <input {...importFile.inputProps} />
      <ImportSourcePicker {...importFile.pickerProps} />
      <Drawer open={addingPie} title="Add pie" onClose={closePieForm}>
        <PieForm
          submitLabel="Add pie"
          onSubmit={async (details) => {
            const pie = await createPie(user.id, account.id, details);
            setPies((current) => [...current, pie]);
            closePieForm();
          }}
        />
      </Drawer>

      <Spotlight open={addingHolding} label="Add holding" onClose={closeHoldingForm}>
        <HoldingSearch
          onSelect={async (item) => {
            const holding = await createHolding(user.id, account.id, {
              ticker: item.symbol,
              name: item.name,
              exchange: item.exchange,
              instrument_type: item.instrument_type,
              website: item.website,
            });
            setHoldings((current) => [...current, holding]);
            closeHoldingForm();
          }}
        />
      </Spotlight>

      <Spotlight open={confirming} label="Delete account" onClose={closeConfirm}>
        <div className="spotlight-confirm">
          <h2>Delete account</h2>
          <p>
            This will permanently delete <strong>{account.name}</strong>. This action cannot be
            undone.
          </p>
          {deleteError && (
            <p className="login-error" role="alert">
              {deleteError}
            </p>
          )}
          <div className="profile-actions">
            <button type="button" className="settings-delete" disabled={busy} onClick={remove}>
              Delete account
            </button>
            <button
              type="button"
              className="button-outline"
              data-autofocus
              onClick={closeConfirm}
            >
              Cancel
            </button>
          </div>
        </div>
      </Spotlight>
    </section>
  );
}
