import { SummaryStrip } from '../../../../shared/components/SummaryStrip/SummaryStrip.jsx';
import './AccountDetail.css';
import { useCallback, useEffect, useRef, useState } from 'react';
import { BsPencil, BsPlusLg, BsTrash, BsUpload } from 'react-icons/bs';
import { Link, useNavigate, useParams } from 'react-router-dom';
import { formatMoneyCompact } from '../../../../utils/format.js';
import { profitClass } from '../../../../utils/profit.js';
import {
  createHolding,
  createPie,
  getAccount,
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
import { useRefreshTick } from '../../hooks/useRefreshTick.js';
import { PieForm } from '../../components/PieForm/PieForm.jsx';
import { PageLoading } from '../../../../shared/components/PageLoading/PageLoading.jsx';
import { Spotlight } from '../../../../shared/components/Spotlight/Spotlight.jsx';
import { SortMenu } from '../../../../shared/components/SortMenu/SortMenu.jsx';
import {
  chooseHoldingSort,
  HOLDING_SORT_OPTIONS,
  loadHoldingSort,
  PIE_SORT_STORAGE_KEY,
  saveHoldingSort,
  sortHoldings,
} from '../../utils/sortHoldings.js';

/**
 * @typedef {{ id: number, name: string, description: string, icon: string, account_type: string, vendor: string,
 *   value: number, cost: number, profit: number, profit_pct: number }} Account
 * @typedef {{ id: number, name: string, description: string, icon: string, value: number,
 *   profit: number, profit_pct: number, holdings: PiePosition[] }} Pie
 * @typedef {{ id: number, ticker: string, name: string, instrument_type: string, icon_url: string,
 *   quantity: number, average_price: number, price: number | null, value: number,
 *   profit: number, profit_pct: number }} Holding
 * @typedef {{ symbol: string, quantity: number, value: number, profit: number,
 *   profit_pct: number }} PiePosition
 */

/**
 * One investment account: its totals, its pies and holdings, and where to edit or delete it.
 *
 * @param {object} props
 * @param {{ id: number, currency?: string, live_refresh_minutes?: number }} props.user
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
  const [holdingSort, setHoldingSort] = useState(loadHoldingSort);
  const [pieSort, setPieSort] = useState(() => loadHoldingSort(PIE_SORT_STORAGE_KEY));
  /** @param {string} key */
  const chooseSort = (key) => {
    const next = chooseHoldingSort(holdingSort, key);
    setHoldingSort(next);
    saveHoldingSort(next);
  };
  /** @param {string} key */
  const choosePieSort = (key) => {
    const next = chooseHoldingSort(pieSort, key);
    setPieSort(next);
    saveHoldingSort(next, PIE_SORT_STORAGE_KEY);
  };
  const importFile = useImportFile(user.id);
  const tick = useRefreshTick(
    user.live_refresh_minutes ?? 5,
    !account || account.unpriced_count > 0 || holdings.some((holding) => holding.price == null),
  );
  const [pies, setPies] = useState(/** @type {Pie[]} */ ([]));
  const [addingPie, setAddingPie] = useState(false);
  const [compact, setCompact] = useState(false);
  const headingRef = useRef(/** @type {HTMLDivElement | null} */ (null));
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
    getAccount(user.id, accountId)
      .then((item) => {
        if (!current) return;
        setAccount(item);
        setHoldings(item.holdings);
        setPies(item.pies);
      })
      .catch((err) => {
        if (current) setLoadError(err instanceof Error ? err.message : String(err));
      });
    return () => {
      current = false;
    };
  }, [user.id, accountId]);

  // The API values the holdings, so asking again is all it takes to refresh them.
  useEffect(() => {
    if (tick === 0) return undefined;
    let current = true;
    getAccount(user.id, accountId)
      .then((item) => {
        if (!current) return;
        setAccount(item);
        setHoldings(item.holdings);
        setPies(item.pies);
      })
      .catch(() => {});
    return () => {
      current = false;
    };
  }, [tick, user.id, accountId]);

  // Show the compact header once the page heading has scrolled out of view.
  const loaded = account !== null;
  useEffect(() => {
    const node = headingRef.current;
    if (!node) return undefined;
    const observer = new IntersectionObserver(([entry]) => setCompact(!entry.isIntersecting));
    observer.observe(node);
    return () => observer.disconnect();
  }, [loaded]);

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
  if (!account) return <PageLoading label="Loading account…" />;

  const hidden = '••••••';
  const pricing = account.unpriced_count > 0;
  const currency = user.currency || 'GBP';
  const totalSign = account.profit < 0 ? '-' : '+';
  /** @param {number} profit @param {number} percent */
  const profitText = (profit, percent) => {
    const sign = profit < 0 ? '-' : '+';
    return `${sign}${money(Math.abs(profit))} (${sign}${Math.abs(percent).toFixed(1)}%)`;
  };
  return (
    <section className="profile" aria-labelledby="account-title">
      {compact && (
        <div className="account-compact">
          <Icon name={account.icon} size={28} />
          <span className="account-compact-name">{account.name}</span>
          <span className="account-compact-figures">
            <strong>{balancesHidden ? hidden : money(account.value)}</strong>
            <span className={profitClass(pricing ? 0 : account.profit, 'muted')}>
              {balancesHidden
                ? '••••'
                : pricing
                  ? 'Loading…'
                  : `${totalSign}${money(Math.abs(account.profit))} (${totalSign}${Math.abs(account.profit_pct).toFixed(1)}%)`}
            </span>
          </span>
        </div>
      )}
      <div className="page-heading" ref={headingRef}>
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

      <SummaryStrip
        items={[
          {
            label: 'Value',
            value: balancesHidden ? hidden : money(account.value),
            short: balancesHidden ? hidden : formatMoneyCompact(account.value, currency),
          },
          {
            label: 'Invested',
            value: balancesHidden ? hidden : money(account.cost),
            short: balancesHidden ? hidden : formatMoneyCompact(account.cost, currency),
          },
          {
            label: 'Profit / loss',
            value: balancesHidden
              ? hidden
              : pricing
                ? 'Loading…'
                : `${totalSign}${money(Math.abs(account.profit))}`,
            short: balancesHidden
              ? hidden
              : pricing
                ? 'Loading…'
                : `${totalSign}${formatMoneyCompact(Math.abs(account.profit), currency)}`,
            pct: balancesHidden
              ? '••••'
              : pricing
                ? ''
                : `${totalSign}${Math.abs(account.profit_pct).toFixed(1)}%`,
            profit: pricing ? 0 : account.profit,
          },
          { label: 'Income / dividends', value: balancesHidden ? hidden : money(0) },
        ]}
      />

      <div className="account-sections">
        <section aria-labelledby="pies-title">
          <div className="account-section-heading">
            <h2 id="pies-title" className="account-section-title">
              Pies
            </h2>
            <div className="account-section-actions">
              <SortMenu
                label="Sort pies"
                options={HOLDING_SORT_OPTIONS}
                sort={pieSort}
                onSelect={choosePieSort}
              />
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
              {sortHoldings(
                pies.map((pie) => ({ ...pie, ticker: pie.name, price: 1 })),
                pieSort,
              ).map((pie) => (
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
                    <span className="muted">
                      {pie.holdings.length === 1 ? '1 holding' : `${pie.holdings.length} holdings`}
                    </span>
                  </span>
                  <span className="holding-figures">
                    <strong>{balancesHidden ? hidden : money(pie.value)}</strong>
                    <span className={profitClass(pie.profit, 'muted')}>
                      {balancesHidden
                        ? '••••'
                        : pie.holdings.some((item) => item.price == null)
                          ? 'Loading…'
                          : profitText(pie.profit, pie.profit_pct)}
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
            <div className="account-section-actions">
              <SortMenu
                label="Sort holdings"
                options={HOLDING_SORT_OPTIONS}
                sort={holdingSort}
                onSelect={chooseSort}
              />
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
              {sortHoldings(holdings, holdingSort).map((holding) => {
                // Until its live price arrives, a holding is valued at what it cost.
                const { value, profit, profit_pct: percent } = holding;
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
                    <span className={profitClass(holding.price == null ? 0 : profit, 'muted')}>
                      {balancesHidden
                        ? '••••'
                        : holding.price == null
                          ? 'Loading…'
                          : profitText(profit, percent)}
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
      <Spotlight open={addingPie} label="Add pie" onClose={closePieForm}>
        <div className="spotlight-confirm">
          <h2>Add pie</h2>
          <PieForm
            submitLabel="Add pie"
            onSubmit={async (details) => {
              const pie = await createPie(user.id, account.id, details);
              setPies((current) => [...current, { holdings: [], value: 0, profit: 0, profit_pct: 0, ...pie }]);
              closePieForm();
            }}
          />
        </div>
      </Spotlight>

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
            <button type="button" className="button-outline" data-autofocus onClick={closeConfirm}>
              Cancel
            </button>
          </div>
        </div>
      </Spotlight>
    </section>
  );
}
