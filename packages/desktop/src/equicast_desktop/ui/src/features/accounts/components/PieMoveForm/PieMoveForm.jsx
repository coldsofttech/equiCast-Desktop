import '../../../../shared/components/HoldingSearch/HoldingSearch.css';
import './PieMoveForm.css';
import { useState } from 'react';
import { BsSearch } from 'react-icons/bs';
import { InstrumentLabel } from '../../../../shared/components/InstrumentLabel/InstrumentLabel.jsx';

// A move may be given to up to 8 decimals, as quantities are held.
const DECIMAL = /^\d+(\.\d{1,8})?$|^\.\d{1,8}$/;

/** @typedef {{ name?: string, icon_url?: string, instrument_type?: string }} InstrumentInfo */

/**
 * @param {number} quantity
 * @returns {string} The quantity with its unit, such as "1 share" or "2 shares".
 */
const shares = (quantity) => `${quantity} ${quantity === 1 ? 'share' : 'shares'}`;

/**
 * The form shown in the Import and Export drawer. It is mounted only while the drawer is open.
 *
 * @param {object} props
 * @param {'import' | 'export'} props.mode Import moves from the account into the pie; export, the
 *   other way.
 * @param {{ symbol: string, quantity: number }[]} props.options What can be moved: holdings of the
 *   source that have a quantity.
 * @param {Record<string, InstrumentInfo>} [props.instruments] Name, icon and type by symbol.
 * @param {(move: {symbol: string, percent: number}) => Promise<void>} props.onSubmit
 */
export function PieMoveForm({ mode, options, instruments = {}, onSubmit }) {
  const importing = mode === 'import';
  const [symbol, setSymbol] = useState(options[0]?.symbol ?? '');
  const [query, setQuery] = useState('');
  const [by, setBy] = useState(/** @type {'percent' | 'shares'} */ ('percent'));
  const [value, setValue] = useState('100');
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  const chosen = options.find((item) => item.symbol === symbol);

  const needle = query.trim().toLowerCase();
  const shown = options.filter(
    (item) =>
      !needle ||
      item.symbol.toLowerCase().includes(needle) ||
      (instruments[item.symbol]?.name ?? '').toLowerCase().includes(needle),
  );

  // What the form asks for, as a percentage of the quantity held and as a number of shares.
  let percent = 0;
  let quantity = 0;
  let valid = false;
  if (chosen && by === 'percent') {
    percent = Number(value);
    valid = DECIMAL.test(value.trim()) && percent > 0 && percent <= 100;
    quantity = Math.round(((chosen.quantity * percent) / 100) * 1e8) / 1e8;
  } else if (chosen) {
    const count = value.trim() === '' ? NaN : Number(value);
    valid = Number.isFinite(count) && count > 0 && count <= chosen.quantity;
    quantity = count;
    percent = count === chosen.quantity ? 100 : Math.round((count / chosen.quantity) * 1e10) / 1e8;
  }

  /** @param {'percent' | 'shares'} next */
  function chooseBy(next) {
    if (next === by) return;
    setBy(next);
    setValue(next === 'percent' ? '100' : String(chosen?.quantity ?? ''));
  }

  /** @param {string} next */
  function chooseSymbol(next) {
    setSymbol(next);
    const held = options.find((item) => item.symbol === next);
    if (by === 'shares') setValue(String(held?.quantity ?? ''));
  }

  /** @param {import('react').FormEvent} event */
  async function submit(event) {
    event.preventDefault();
    setError('');
    setBusy(true);
    try {
      await onSubmit({ symbol, percent });
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
      setBusy(false);
    }
  }

  if (options.length === 0) {
    return (
      <p className="muted">
        {importing
          ? 'This account has no holding with a quantity to move into the pie.'
          : 'This pie has no holding with a quantity to move into the account.'}
      </p>
    );
  }
  return (
    <form className="drawer-form" onSubmit={submit}>
      <p className="muted">
        {importing
          ? 'The quantity moves out of the account into the pie; targets do not change.'
          : 'The quantity moves out of the pie into the account; its target stays.'}
      </p>
      <div className="spotlight-form pie-move-picker">
        <label className="holding-search">
          <span className="visually-hidden">Search holdings</span>
          <BsSearch aria-hidden="true" />
          <input
            type="search"
            placeholder="Search ticker or name…"
            autoComplete="off"
            value={query}
            onChange={(event) => setQuery(event.target.value)}
          />
        </label>
        <ul className="holding-list" aria-label="Holdings">
          {shown.map((item) => (
            <li key={item.symbol}>
              <button
                type="button"
                className={`holding-item holding-choice${item.symbol === symbol ? ' pie-move-selected' : ''}`}
                aria-pressed={item.symbol === symbol}
                onClick={() => chooseSymbol(item.symbol)}
              >
                <InstrumentLabel instrument={{ symbol: item.symbol, ...instruments[item.symbol] }} />
                <span className="muted pie-move-held">{shares(item.quantity)}</span>
              </button>
            </li>
          ))}
          {shown.length === 0 && <li className="muted pie-move-none">No matches found.</li>}
        </ul>
      </div>
      <div className="pie-move-by" role="group" aria-label="Move by">
        <button
          type="button"
          className="holding-choice"
          aria-pressed={by === 'percent'}
          onClick={() => chooseBy('percent')}
        >
          Percentage
        </button>
        <button
          type="button"
          className="holding-choice"
          aria-pressed={by === 'shares'}
          onClick={() => chooseBy('shares')}
        >
          Shares
        </button>
      </div>
      <label>
        {by === 'percent' ? 'Percentage of the quantity held' : 'Number of shares'}
        <span className="login-field">
          <input
            type="text"
            inputMode="decimal"
            value={value}
            aria-invalid={!valid}
            onChange={(event) => setValue(event.target.value)}
          />
        </span>
      </label>
      {chosen && valid && (
        <p className="muted">
          {by === 'percent'
            ? `Moves about ${quantity} of ${shares(chosen.quantity)}.`
            : `Moves ${Math.round(percent * 1e4) / 1e4}% of ${shares(chosen.quantity)}.`}
        </p>
      )}
      {error && (
        <p className="login-error" role="alert">
          {error}
        </p>
      )}
      <div className="profile-actions">
        <button
          type="submit"
          className="login-submit profile-save"
          disabled={busy || !valid}
        >
          {importing ? 'Import into pie' : 'Export to account'}
        </button>
      </div>
    </form>
  );
}
