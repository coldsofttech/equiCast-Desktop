import './HoldingDetail.css';
import { useEffect, useMemo, useRef, useState } from 'react';
import { useParams } from 'react-router-dom';
import { getInstrument, getMarketStatus } from '../../../../api/instruments/index.js';
import { CagrCard } from '../../../../charts/cagr/CagrCard.jsx';
import { normalise } from '../../../../charts/price/helpers/compareTypes.js';
import { PriceChart } from '../../../../charts/price/PriceChart.jsx';
import { DividendsCard } from '../../../../charts/dividends/DividendsCard.jsx';
import { PressureCard } from '../../../../charts/pressure/PressureCard.jsx';
import { AboutCard } from '../../components/AboutCard/AboutCard.jsx';
import { AccountChip } from '../../components/AccountChip/AccountChip.jsx';
import { accountsOf } from '../../components/OwnedShares/ownedShares.js';
import { useOwnedShares } from '../../components/OwnedShares/useOwnedShares.js';
import { CompactFigures } from '../../components/CompactFigures/CompactFigures.jsx';
import { HoldingSummary } from '../../components/HoldingSummary/HoldingSummary.jsx';
import { IsinCard } from '../../components/IsinCard/IsinCard.jsx';
import { OwnedShares } from '../../components/OwnedShares/OwnedShares.jsx';
import { Transactions } from '../../../../shared/components/Transactions/Transactions.jsx';
import { NewsCard } from '../../components/NewsCard/NewsCard.jsx';
import { StatsCard } from '../../components/StatsCard/StatsCard.jsx';
import { LivePrice } from '../../components/LivePrice/LivePrice.jsx';
import { InstrumentGlyph } from '../../../../shared/components/InstrumentLabel/InstrumentLabel.jsx';
import { PageLoading } from '../../../../shared/components/PageLoading/PageLoading.jsx';
import { useLiveQuote } from '../../../../api/instruments/index.js';

/**
 * @typedef {object} Instrument
 * @property {string} symbol
 * @property {string} [name]
 * @property {string} [icon_url]
 * @property {string} [exchange]
 * @property {string} [quote_type]
 * @property {string} [tax_domicile]
 */

/**
 * One security: its name, ticker, icon and identifying details.
 *
 * @param {{ user?: {
 *   id: number,
 *   live_refresh_minutes?: number,
 *   default_period?: string,
 *   news_days?: number,
 *   currency?: string,
 * } | null, balancesHidden?: boolean }} props
 */
export function HoldingDetail({ user, balancesHidden = false }) {
  const symbol = useParams().symbol ?? '';
  // Each result is tagged with the symbol it was fetched for, so a stale one is ignored
  // on navigation without resetting state inside the effects.
  const [loaded, setLoaded] = useState(
    /** @type {{ symbol: string, item?: Instrument, error?: string } | null} */ (null),
  );
  const [market, setMarket] = useState(
    /** @type {{ symbol: string, open: boolean | null } | null} */ (null),
  );
  const [failedIcon, setFailedIcon] = useState('');
  const [compact, setCompact] = useState(false);
  const headingRef = useRef(null);
  const { rows: owned, reload: reloadOwned } = useOwnedShares(user?.id, symbol);
  const accounts = useMemo(() => accountsOf(owned), [owned]);
  const [pickedAccount, setPickedAccount] = useState(/** @type {number | null} */ (null));
  const account = accounts.find((item) => item.id === pickedAccount) ?? accounts[0];
  const live = useLiveQuote(symbol, user?.live_refresh_minutes ?? 5);

  const current = loaded?.symbol === symbol ? loaded : null;
  const instrument = current?.item ?? null;
  const loadError = current?.error ?? '';
  const marketOpen = market?.symbol === symbol ? market.open : null;
  const iconFailed = Boolean(instrument?.icon_url) && instrument?.icon_url === failedIcon;

  useEffect(() => {
    const node = headingRef.current;
    if (!node) return undefined;
    const observer = new IntersectionObserver(([entry]) => setCompact(!entry.isIntersecting));
    observer.observe(node);
    return () => observer.disconnect();
  }, [instrument]);

  useEffect(() => {
    let active = true;
    getInstrument(symbol)
      .then((item) => {
        if (active) setLoaded({ symbol, item });
      })
      .catch((err) => {
        if (active) setLoaded({ symbol, error: err.message });
      });
    return () => {
      active = false;
    };
  }, [symbol]);

  useEffect(() => {
    let active = true;
    getMarketStatus(symbol)
      .then((status) => {
        if (active) setMarket({ symbol, open: status.open });
      })
      .catch(() => {
        if (active) setMarket({ symbol, open: null });
      });
    return () => {
      active = false;
    };
  }, [symbol]);

  if (loadError) {
    return (
      <section className="profile">
        <p className="login-error" role="alert">
          {loadError}
        </p>
      </section>
    );
  }
  if (!instrument) return <PageLoading label={`Loading ${symbol}…`} />;
  const showGlyph = !instrument.icon_url || iconFailed;

  return (
    <section className="profile" aria-labelledby="holding-title">
      {compact && (
        <div
          className={`holding-compact${
            marketOpen === null ? '' : marketOpen ? ' market-open' : ' market-closed'
          }`}
          title={marketOpen === null ? undefined : marketOpen ? 'Market open' : 'Market closed'}
        >
          {instrument.icon_url && !iconFailed && (
            <img className="holding-compact-logo" src={instrument.icon_url} alt="" />
          )}
          {showGlyph && (
            <InstrumentGlyph
              symbol={instrument.symbol}
              type={instrument.quote_type}
              className="holding-compact-logo"
            />
          )}
          <span className="holding-compact-name">{instrument.name || instrument.symbol}</span>
          {instrument.exchange && <span className="chip">{instrument.exchange}</span>}
          {instrument.quote_type && <span className="chip">{instrument.quote_type}</span>}
          {account && <span className="chip account-chip">{account.name}</span>}
          {live && (
            <span className="holding-compact-price">
              <LivePrice quote={live} compact />
            </span>
          )}
          {account && (
            <CompactFigures
              holding={account}
              currency={user?.currency}
              balancesHidden={balancesHidden}
            />
          )}
        </div>
      )}
      <div className="page-heading" ref={headingRef}>
        <div className="account-card-summary">
          {instrument.icon_url && !iconFailed && (
            <img
              className="holding-logo"
              src={instrument.icon_url}
              alt=""
              width={72}
              height={72}
              onError={() => setFailedIcon(instrument.icon_url ?? '')}
            />
          )}
          {showGlyph && (
            <InstrumentGlyph
              symbol={instrument.symbol}
              type={instrument.quote_type}
              className="holding-logo"
            />
          )}
          <div className="holding-heading">
            <h2 className="eyebrow">Holding</h2>
            <h1 id="holding-title" className="page-title">
              {instrument.name || instrument.symbol}
            </h1>
            <p className="muted">{instrument.symbol}</p>
            <div className="holding-badges">
              {marketOpen !== null && (
                <span className={`chip ${marketOpen ? 'market-open' : 'market-closed'}`}>
                  {marketOpen ? 'Market open' : 'Market closed'}
                </span>
              )}
              {[
                ['exchange', instrument.exchange],
                ['quote_type', instrument.quote_type],
                ['tax_domicile', instrument.tax_domicile],
              ]
                .filter(([, value]) => value)
                .map(([key, value]) => (
                  <span key={key} className="chip">
                    {value}
                  </span>
                ))}
              {user && (
                <IsinCard
                  key={`${instrument.symbol}|${instrument.exchange}`}
                  userId={user.id}
                  instrument={instrument}
                />
              )}
              <AccountChip accounts={accounts} selectedId={account?.id ?? null} onSelect={setPickedAccount} />
            </div>
          </div>
        </div>
        <LivePrice quote={live} />
      </div>
      {account && (
        <HoldingSummary
          holding={account}
          currency={user?.currency}
          balancesHidden={balancesHidden}
        />
      )}
      <PriceChart
        symbol={instrument.symbol}
        name={instrument.name}
        instrumentType={instrument.quote_type}
        livePrice={live?.price}
        averagePrice={account ? (account.baseAveragePrice ?? account.averagePrice) : null}
        currency={live?.currency}
        refreshMinutes={user?.live_refresh_minutes ?? 5}
        defaultPeriod={user?.default_period ?? 'MAX'}
      />
      <NewsCard symbol={instrument.symbol} days={user?.news_days ?? 30} />
      <div className="holding-split">
        <div className="holding-split-col">
          <CagrCard
            symbol={instrument.symbol}
            rateChange={normalise(instrument.quote_type) === 'currency'}
            // Only a total-return index (e.g. ^SP500TR) reinvests dividends; other indices are price-only.
            priceOnly={
              normalise(instrument.quote_type) === 'index' && !/TR$/i.test(instrument.symbol)
            }
            // Funds pay capital gain distributions as well as dividends.
            income={
              ['etf', 'mutualfund'].includes(normalise(instrument.quote_type))
                ? 'distributions'
                : 'dividends'
            }
          />
          {!['mutualfund', 'future', 'currency', 'cryptocurrency'].includes(
            normalise(instrument.quote_type),
          ) && (
            <PressureCard
              symbol={instrument.symbol}
              isIndex={normalise(instrument.quote_type) === 'index'}
            />
          )}
        </div>
        <div className="holding-split-col">
          <StatsCard symbol={instrument.symbol} type={instrument.quote_type} />
        </div>
      </div>
      {!['index', 'future', 'currency', 'cryptocurrency'].includes(
        normalise(instrument.quote_type),
      ) && <DividendsCard symbol={instrument.symbol} currency={user?.currency ?? 'GBP'} />}
      <OwnedShares
        userId={user?.id}
        symbol={instrument.symbol}
        rows={owned}
        onRemoved={reloadOwned}
        accountId={account?.id}
        currency={user?.currency}
        balancesHidden={balancesHidden}
      />
      <AboutCard symbol={instrument.symbol} />
      <Transactions
        key={account?.id}
        userId={user?.id}
        accountId={account?.id}
        symbol={instrument.symbol}
        currency={user?.currency ?? 'GBP'}
        marketCurrency={owned.find((row) => row.accountId === account?.id)?.listingCurrency}
        balancesHidden={balancesHidden}
        onChanged={reloadOwned}
      />
    </section>
  );
}
