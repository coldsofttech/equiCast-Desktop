import { useEffect, useRef, useState } from 'react';

import { getClose, getLiveQuote } from '../../../api/instruments/instruments.js';
import { SymbolSearch } from '../SymbolSearch/SymbolSearch.jsx';

const today = () => new Date().toISOString().slice(0, 10);

/**
 * Whether a trade in this currency needs an exchange rate to the user's.
 * @param {string} currency
 * @param {string} userCurrency
 */
export const needsRate = (currency, userCurrency) =>
  Boolean(currency) && currency.toUpperCase() !== userCurrency.toUpperCase();

/**
 * Add or change a trade. Mounted only while its dialog is open.
 * @param {object} props
 * @param {import('./useTransactions.js').Transaction | null} props.trade The trade to change, or null to add.
 * @param {string} [props.symbol] The instrument's ticker; leave out to pick one from `choices`.
 * @param {string} [props.currency] The instrument's currency.
 * @param {{ symbol: string, currency?: string }[]} [props.choices] Holdings to pick, or any symbol found by search.
 * @param {{ id: number, name: string }[]} [props.pies] The pies a trade can go in, besides the account.
 * @param {string} props.userCurrency
 * @param {(values: import('../../../api/accounts/transactions.js').TransactionValues, symbol: string, found?: import('../SymbolSearch/SymbolSearch.jsx').SearchItem) => Promise<void>} props.onSubmit
 */
export function TransactionForm({
  trade,
  symbol = '',
  currency = '',
  choices,
  pies,
  userCurrency,
  onSubmit,
}) {
  const [picked, setPicked] = useState(trade?.ticker ?? symbol);
  const [found, setFound] = useState(
    /** @type {import('../SymbolSearch/SymbolSearch.jsx').SearchItem | undefined} */ (undefined),
  );
  const [pieId, setPieId] = useState(0);
  const chosen = choices?.find((choice) => choice.symbol === picked);
  const [looked, setLooked] = useState({ symbol: '', currency: '' });
  const known = chosen?.currency || currency;
  const market = trade ? currency : known || (looked.symbol === picked ? looked.currency : '');
  const [date, setDate] = useState(trade && !trade.opening ? trade.trade_date : today());
  const [side, setSide] = useState(trade?.side ?? 'BUY');
  const [quantity, setQuantity] = useState(trade ? String(trade.quantity) : '');
  const [price, setPrice] = useState(trade ? String(trade.price) : '');
  const [rate, setRate] = useState(trade?.fx_rate ? String(trade.fx_rate) : '');
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  const rated = needsRate(trade?.currency ?? market, userCurrency);

  const dateRef = useRef(date);
  const pickDateRef = useRef(pickDate);
  dateRef.current = date;
  pickDateRef.current = pickDate;

  // A symbol that isn't held has no known currency, so ask the market for it.
  useEffect(() => {
    if (trade || !picked || known) return undefined;
    let current = true;
    getLiveQuote(picked, 5)
      .then((quote) => {
        if (!current) return;
        const found = quote?.currency ?? '';
        setLooked({ symbol: picked, currency: found });
        if (needsRate(found, userCurrency)) pickDateRef.current(dateRef.current, found);
      })
      .catch(() => {
        // Without a currency the rate field stays hidden, as before.
      });
    return () => {
      current = false;
    };
  }, [trade, picked, known, userCurrency]);

  /** Fill the price and rate with that day's close; a failed lookup leaves them as typed. */
  async function pickDate(/** @type {string} */ day, /** @type {string} */ inCurrency = market) {
    setDate(day);
    if (!day) return;
    const withRate = needsRate(trade?.currency ?? inCurrency, userCurrency);
    try {
      const found = await getClose(picked, day, trade?.currency ?? inCurrency, withRate ? userCurrency : '');
      if (found.close != null) setPrice(String(found.close));
      if (withRate && found.fx_rate != null) setRate(String(found.fx_rate));
    } catch {
      // The fields stay editable, so the user can type them.
    }
  }

  /** @param {import('react').FormEvent} event */
  async function submit(event) {
    event.preventDefault();
    setError('');
    if (choices && !trade && !found && !chosen) {
      setError('Search for a holding and pick one of the results.');
      return;
    }
    setBusy(true);
    try {
      await onSubmit({
        trade_date: date,
        side,
        quantity: Number(quantity),
        price: Number(price),
        fx_rate: rated && rate ? Number(rate) : null,
        ...(pies && !trade ? { pie_id: pieId } : {}),
      }, picked, found);
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
      setBusy(false);
    }
  }

  const required = (
    <span className="required-mark" aria-hidden="true">
      *
    </span>
  );
  return (
    <form className="drawer-form" onSubmit={submit}>
      <p className="muted">Fields marked * are required.</p>
      {choices && (
        <label>
          <span>Holding {required}</span>
          {trade ? (
            <span className="login-field">
              <input disabled value={picked} />
            </span>
          ) : (
            <SymbolSearch
              value={picked}
              label="Holding"
              placeholder="Type a symbol or name, then press Enter to search"
              onChange={(next, item) => {
                setPicked(next);
                setFound(item);
              }}
            />
          )}
        </label>
      )}
      {pies && !trade && (
        <label>
          <span>Pie {required}</span>
          <span className="login-field">
            <select value={pieId} onChange={(e) => setPieId(Number(e.target.value))}>
              <option value={0}>Account (no pie)</option>
              {pies.map((pie) => (
                <option key={pie.id} value={pie.id}>
                  {pie.name}
                </option>
              ))}
            </select>
          </span>
        </label>
      )}
      <label>
        <span>Date {required}</span>
        <span className="login-field">
          <input type="date" required max={today()} value={date} onChange={(e) => pickDate(e.target.value)} />
        </span>
      </label>
      <label>
        <span>Type {required}</span>
        <span className="login-field">
          <select value={side} onChange={(e) => setSide(e.target.value)}>
            <option value="BUY">Buy</option>
            <option value="SELL">Sell</option>
          </select>
        </span>
      </label>
      <label>
        <span>Shares {required}</span>
        <span className="login-field">
          <input type="number" required min="0" step="any" value={quantity} onChange={(e) => setQuantity(e.target.value)} />
        </span>
      </label>
      <label>
        <span>
          Price per share{market ? ` (${market})` : ''} {required}
        </span>
        <span className="login-field">
          <input type="number" required min="0" step="any" value={price} onChange={(e) => setPrice(e.target.value)} />
        </span>
      </label>
      {rated && (
        <label>
          <span>Exchange rate to {userCurrency}</span>
          <span className="login-field">
            <input type="number" min="0" step="any" value={rate} onChange={(e) => setRate(e.target.value)} />
          </span>
        </label>
      )}
      {error && (
        <p className="login-error" role="alert">
          {error}
        </p>
      )}
      <div className="profile-actions">
        <button type="submit" className="login-submit profile-save" disabled={busy}>
          {trade ? 'Save changes' : 'Add transaction'}
        </button>
      </div>
    </form>
  );
}
