import { SummaryStrip } from '../../../../shared/components/SummaryStrip/SummaryStrip.jsx';
import '../AccountDetail/AccountDetail.css';
import './PieDetail.css';
import { useEffect, useRef, useState } from 'react';
import { BsBoxArrowInDown, BsBoxArrowUp, BsPencil } from 'react-icons/bs';
import { Link, useParams } from 'react-router-dom';
import { formatMoneyCompact } from '../../../../utils/format.js';
import { profitClass } from '../../../../utils/profit.js';
import {
  exportFromPie,
  getAccount,
  importIntoPie,
  listHoldings,
  listPieHoldings,
  listPies,
  replacePieHoldings,
} from '../../../../api/accounts/index.js';
import { getInstrument } from '../../../../api/instruments/index.js';
import { AllocationEditor } from '../../components/AllocationEditor/AllocationEditor.jsx';
import { PieMoveForm } from '../../components/PieMoveForm/PieMoveForm.jsx';
import { Drawer } from '../../../../shared/components/Drawer/Drawer.jsx';
import { Icon } from '../../../../icons/Icon.jsx';
import { PageLoading } from '../../../../shared/components/PageLoading/PageLoading.jsx';
import { SortMenu } from '../../../../shared/components/SortMenu/SortMenu.jsx';
import {
  chooseHoldingSort,
  HOLDING_SORT_OPTIONS,
  loadHoldingSort,
  saveHoldingSort,
  sortHoldings,
} from '../../utils/sortHoldings.js';
import { EmptyState } from '../../../../shared/components/EmptyState/EmptyState.jsx';
import { HoldingCard } from '../../../../shared/components/HoldingCard/HoldingCard.jsx';
import { PieAllocations } from '../../components/PieAllocations/PieAllocations.jsx';
import { PieValueChart } from '../../components/PieValueChart/PieValueChart.jsx';

/**
 * @typedef {{ id: number, name: string, description: string, icon: string }} Pie
 * @typedef {{ symbol: string, target_pct: number, quantity: number, average_price: number,
 *   price: number | null, value: number | null, actual_pct: number | null,
 *   drift_pct: number | null }} PieHolding
 */

/**
 * @param {number | null} value
 * @param {string} [suffix]
 */
const percent = (value, suffix = '%') => (value === null ? '—' : `${value.toFixed(2)}${suffix}`);

/**
 * One pie: its holdings with each target allocation, actual weight and drift. Read-only.
 *
 * @param {object} props
 * @param {{ id: number, currency?: string, live_refresh_minutes?: number, default_period?: string }} props.user
 * @param {boolean} [props.balancesHidden]
 */
export function PieDetail({ user, balancesHidden = false }) {
  const params = useParams();
  const accountId = Number(params.accountId);
  const pieId = Number(params.pieId);
  /** @param {number} amount */
  const money = (amount) =>
    new Intl.NumberFormat(undefined, {
      style: 'currency',
      currency: user.currency || 'GBP',
      currencyDisplay: 'narrowSymbol',
    }).format(amount);
  const [pie, setPie] = useState(/** @type {Pie | null} */ (null));
  const [holdings, setHoldings] = useState(/** @type {PieHolding[]} */ ([]));
  const [accountName, setAccountName] = useState('');
  const [compact, setCompact] = useState(false);
  const [holdingSort, setHoldingSort] = useState(loadHoldingSort);
  const headingRef = useRef(/** @type {HTMLDivElement | null} */ (null));
  const [instruments, setInstruments] = useState(
    /** @type {Record<string, { name: string, icon_url: string, instrument_type: string }>} */ ({}),
  );
  const [loadError, setLoadError] = useState('');
  const [editing, setEditing] = useState(false);
  const [moving, setMoving] = useState(/** @type {'import' | 'export' | null} */ (null));
  const [moveOptions, setMoveOptions] = useState(
    /** @type {{ symbol: string, quantity: number }[]} */ ([]),
  );
  const [moveError, setMoveError] = useState('');

  // Start from a blank page when the route points at another pie.
  const loadKey = `${user.id}/${accountId}/${pieId}`;
  const [shownKey, setShownKey] = useState(loadKey);
  if (shownKey !== loadKey) {
    setShownKey(loadKey);
    setPie(null);
    setHoldings([]);
    setLoadError('');
    setEditing(false);
    setMoving(null);
    setMoveError('');
  }

  useEffect(() => {
    let current = true;
    Promise.all([
      listPies(user.id, accountId),
      listPieHoldings(user.id, accountId, pieId),
      getAccount(user.id, accountId),
      listHoldings(user.id, accountId),
    ])
      .then(([pies, items, owner, positions]) => {
        if (!current) return;
        setInstruments(
          Object.fromEntries(
            positions.map(
              (
                /** @type {{ ticker: string, name: string, icon_url: string, instrument_type: string }} */ item,
              ) => [
                item.ticker,
                { name: item.name, icon_url: item.icon_url, instrument_type: item.instrument_type },
              ],
            ),
          ),
        );
        const found = pies.find((/** @type {Pie} */ item) => item.id === pieId);
        if (!found) throw new Error('pie not found');
        setPie(found);
        setAccountName(owner.name);
        setHoldings(items);
      })
      .catch((err) => {
        if (current) setLoadError(err instanceof Error ? err.message : String(err));
      });
    return () => {
      current = false;
    };
  }, [user.id, accountId, pieId]);

  // Holdings the account does not hold have no details yet (including ones just allocated): look
  // each one up once, retrying, since the market can be slow the first time it sees a symbol.
  const requested = useRef(/** @type {Set<string>} */ (new Set()));
  const mounted = useRef(true);
  useEffect(() => {
    mounted.current = true;
    return () => {
      mounted.current = false;
    };
  }, []);
  useEffect(() => {
    const missing = holdings
      .map((item) => item.symbol)
      .filter((symbol) => !instruments[symbol] && !requested.current.has(symbol));
    missing.forEach((symbol) => requested.current.add(symbol));
    /** @param {string} symbol @param {number} [attempts] */
    const lookup = async (symbol, attempts = 3) => {
      try {
        return await getInstrument(symbol);
      } catch (err) {
        if (attempts <= 1 || !mounted.current) throw err;
        await new Promise((resolve) => setTimeout(resolve, 1500));
        return lookup(symbol, attempts - 1);
      }
    };
    missing.forEach((symbol) => {
      lookup(symbol)
        .then((item) => {
          if (!mounted.current) return;
          setInstruments((existing) => ({
            ...existing,
            [symbol]: {
              name: item.name,
              icon_url: item.icon_url,
              instrument_type: item.quote_type,
            },
          }));
        })
        .catch(() => requested.current.delete(symbol));
    });
  }, [holdings, instruments]);

  // Show the compact header once the page heading has scrolled out of view.
  useEffect(() => {
    const node = headingRef.current;
    if (!node) return undefined;
    const observer = new IntersectionObserver(([entry]) => setCompact(!entry.isIntersecting));
    observer.observe(node);
    return () => observer.disconnect();
  }, [pie]);

  /** @param {string} key */
  const chooseSort = (key) => {
    const next = chooseHoldingSort(holdingSort, key);
    setHoldingSort(next);
    saveHoldingSort(next);
  };

  const closeMove = () => setMoving(null);

  /** @param {'import' | 'export'} mode */
  async function openMove(mode) {
    setMoveError('');
    try {
      const source =
        mode === 'import'
          ? (await listHoldings(user.id, accountId)).map(
              (/** @type {{ticker: string, quantity: number}} */ item) => ({
                symbol: item.ticker,
                quantity: item.quantity,
              }),
            )
          : holdings.map((item) => ({ symbol: item.symbol, quantity: item.quantity }));
      setMoveOptions(source.filter((item) => item.quantity > 0));
      setMoving(mode);
    } catch (err) {
      setMoveError(err instanceof Error ? err.message : String(err));
    }
  }

  if (loadError) {
    return (
      <section className="profile">
        <p className="login-error" role="alert">
          {loadError}
        </p>
        <Link to={`/accounts/${accountId}`}>Back to account</Link>
      </section>
    );
  }
  if (!pie) return <PageLoading label="Loading pie…" />;

  const hidden = '••••••';
  const value = holdings.reduce((sum, item) => sum + (item.value ?? 0), 0);
  const invested = holdings.reduce((sum, item) => sum + item.quantity * item.average_price, 0);
  const profit = value - invested;
  const profitPct = invested > 0 ? (profit / invested) * 100 : 0;
  const currency = user.currency || 'GBP';
  const sign = profit < 0 ? '-' : '+';
  return (
    <section className="profile" aria-labelledby="pie-title">
      {compact && (
        <div className="pie-compact">
          <Icon name={pie.icon} size={28} />
          <span className="pie-compact-name">{pie.name}</span>
          {accountName && <span className="chip">{accountName}</span>}
          <span className="pie-compact-figures">
            <strong>{balancesHidden ? hidden : money(value)}</strong>
            <span className={profitClass(profit, 'muted')}>
              {balancesHidden ? '••••' : `${sign}${Math.abs(profitPct).toFixed(1)}%`}
            </span>
          </span>
        </div>
      )}
      <div className="page-heading" ref={headingRef}>
        <div className="account-card-summary">
          <Icon name={pie.icon} size={72} />
          <div>
            <h2 className="eyebrow">Pie</h2>
            <h1 id="pie-title" className="page-title">
              {pie.name}
            </h1>
            {accountName && <span className="chip">{accountName}</span>}
            {pie.description && <p className="muted">{pie.description}</p>}
          </div>
        </div>
        {!editing && (
          <div className="account-actions">
            <button
              type="button"
              className="icon-button"
              aria-label="Import"
              title="Import"
              onClick={() => openMove('import')}
            >
              <BsBoxArrowInDown aria-hidden="true" />
            </button>
            <button
              type="button"
              className="icon-button"
              aria-label="Export"
              title="Export"
              onClick={() => openMove('export')}
            >
              <BsBoxArrowUp aria-hidden="true" />
            </button>
            <button
              type="button"
              className="icon-button"
              aria-label="Edit allocations"
              title="Edit allocations"
              onClick={() => setEditing(true)}
            >
              <BsPencil aria-hidden="true" />
            </button>
          </div>
        )}
      </div>

      <SummaryStrip
        items={[
          {
            label: 'Value',
            value: balancesHidden ? hidden : money(value),
            short: balancesHidden ? hidden : formatMoneyCompact(value, currency),
          },
          {
            label: 'Invested',
            value: balancesHidden ? hidden : money(invested),
            short: balancesHidden ? hidden : formatMoneyCompact(invested, currency),
          },
          {
            label: 'Profit / loss',
            value: balancesHidden ? hidden : `${sign}${money(Math.abs(profit))}`,
            short: balancesHidden
              ? hidden
              : `${sign}${formatMoneyCompact(Math.abs(profit), currency)}`,
            pct: balancesHidden ? '••••' : `${sign}${Math.abs(profitPct).toFixed(1)}%`,
            profit,
          },
          { label: 'Income / dividends', value: balancesHidden ? hidden : money(0) },
        ]}
      />

      {pie && !editing && (
        <PieValueChart user={user} accountId={accountId} pieId={pieId} pieName={pie.name} />
      )}

      <section aria-labelledby="pie-holdings-title">
        <div className="account-section-heading">
          <h2 id="pie-holdings-title" className="account-section-title">
            Holdings
          </h2>
          {!editing && holdings.length > 1 && (
            <div className="account-section-actions">
              <SortMenu
                label="Sort holdings"
                options={HOLDING_SORT_OPTIONS}
                sort={holdingSort}
                onSelect={chooseSort}
              />
            </div>
          )}
        </div>
        {moveError && (
          <p className="login-error" role="alert">
            {moveError}
          </p>
        )}
        {editing ? (
          <AllocationEditor
            holdings={holdings}
            instruments={instruments}
            onCancel={() => setEditing(false)}
            onSave={async (allocations) => {
              setHoldings(await replacePieHoldings(user.id, accountId, pieId, allocations));
              setEditing(false);
            }}
          />
        ) : holdings.length === 0 ? (
          <div className="profile-card">
            <EmptyState
              title="No holdings yet"
              description="Holdings in this pie, with their target allocation, will show up here."
            />
          </div>
        ) : (
          <ul className="holding-list">
            {sortHoldings(
              holdings.map((holding) => {
                const cost = holding.quantity * holding.average_price;
                const gain = (holding.value ?? cost) - cost;
                return {
                  holding,
                  cost,
                  gain,
                  name: instruments[holding.symbol]?.name ?? '',
                  ticker: holding.symbol,
                  value: holding.value ?? cost,
                  profit: gain,
                  profit_pct: cost > 0 ? (gain / cost) * 100 : 0,
                  price: holding.value === null ? null : 1,
                };
              }),
              holdingSort,
            ).map(({ holding, gain, profit_pct: gainPct }) => {
              const gainSign = gain < 0 ? '-' : '+';
              const instrument = instruments[holding.symbol];
              return (
                <HoldingCard
                  key={holding.symbol}
                  ticker={holding.symbol}
                  name={instrument?.name}
                  instrumentType={instrument?.instrument_type}
                  iconUrl={instrument?.icon_url}
                  quantity={holding.quantity}
                  detail={
                    <span title="Actual % / allocated %">
                      {percent(holding.actual_pct)} / {percent(holding.target_pct)}
                    </span>
                  }
                  value={
                    holding.value === null ? '—' : balancesHidden ? hidden : money(holding.value)
                  }
                >
                  <span className={profitClass(gain, 'muted')}>
                    {balancesHidden
                      ? '••••'
                      : `${gainSign}${money(Math.abs(gain))} (${gainSign}${Math.abs(gainPct).toFixed(1)}%)`}
                  </span>
                </HoldingCard>
              );
            })}
          </ul>
        )}
      </section>

      <PieAllocations
        user={user}
        accountId={accountId}
        pieId={pieId}
        refreshKey={holdings}
        holdings={holdings}
        instruments={instruments}
        money={money}
      />

      <Drawer
        open={moving !== null}
        title={moving === 'import' ? 'Import into pie' : 'Export to account'}
        onClose={closeMove}
      >
        {moving && (
          <PieMoveForm
            mode={moving}
            options={moveOptions}
            instruments={instruments}
            onSubmit={async (move) => {
              const run = moving === 'import' ? importIntoPie : exportFromPie;
              setHoldings(await run(user.id, accountId, pieId, move));
              closeMove();
            }}
          />
        )}
      </Drawer>
    </section>
  );
}
