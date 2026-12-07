import './SymbolSearch.css';
import { useState } from 'react';
import { searchMarket } from '../../../api/instruments/index.js';
import { InstrumentLabel } from '../InstrumentLabel/InstrumentLabel.jsx';

/** @typedef {{ symbol: string, exchange: string, [field: string]: any }} SearchItem */

/**
 * A symbol box that searches the market on Enter and lists what it finds under the box, like the
 * search spotlight: each result shows its icon, symbol, name and type. The arrow keys move between
 * the box and the results, Enter or a click picks one, and Escape closes the list.
 *
 * @param {object} props
 * @param {string} props.value
 * @param {(symbol: string, item?: SearchItem) => void} props.onChange Called as the user types, and
 *   with the result too when one is picked.
 * @param {string} props.label Accessible name of the box.
 * @param {string} [props.fallbackQuery] What to search for when the box is empty.
 * @param {string} [props.placeholder]
 */
export function SymbolSearch({
  value,
  onChange,
  label,
  fallbackQuery = '',
  placeholder = 'Type a symbol, then press Enter to search',
}) {
  const [results, setResults] = useState(/** @type {SearchItem[] | null} */ (null));
  const [searching, setSearching] = useState(false);
  const [problem, setProblem] = useState('');

  /** @param {import('react').KeyboardEvent<HTMLInputElement>} event */
  async function onKeyDown(event) {
    if (event.key !== 'Enter') return;
    event.preventDefault();
    const text = value.trim() || fallbackQuery;
    if (!text) return;
    setProblem('');
    setSearching(true);
    try {
      setResults(await searchMarket(text));
    } catch (err) {
      setResults(null);
      setProblem(err instanceof Error ? err.message : String(err));
    } finally {
      setSearching(false);
    }
  }

  /** @param {SearchItem} item */
  function choose(item) {
    onChange(item.symbol, item);
    setResults(null);
  }

  /**
   * Moves focus through the box and the result buttons with the arrow keys, and closes the list on
   * Escape.
   * @param {import('react').KeyboardEvent<HTMLDivElement>} event
   */
  function navigate(event) {
    if (event.key === 'Escape') {
      setResults(null);
      setProblem('');
      return;
    }
    if (event.key !== 'ArrowDown' && event.key !== 'ArrowUp') return;
    const stops = /** @type {HTMLElement[]} */ ([
      ...event.currentTarget.querySelectorAll('input, button.holding-choice'),
    ]);
    const index = stops.indexOf(/** @type {HTMLElement} */ (document.activeElement));
    if (index < 0) return;
    event.preventDefault();
    const step = event.key === 'ArrowDown' ? 1 : -1;
    stops[Math.min(Math.max(index + step, 0), stops.length - 1)].focus();
  }

  return (
    // The key handler only moves focus between this box's own controls, which each stay operable.
    // eslint-disable-next-line jsx-a11y/no-static-element-interactions
    <div className="symbol-search" onKeyDown={navigate}>
      <span className="login-field">
        <input
          type="text"
          aria-label={label}
          placeholder={placeholder}
          autoComplete="off"
          maxLength={20}
          value={value}
          onChange={(event) => onChange(event.target.value)}
          onKeyDown={onKeyDown}
        />
      </span>
      {(searching || problem || results) && (
        <div className="symbol-search-results">
          {searching && (
            <p className="muted" role="status">
              Searching…
            </p>
          )}
          {problem && (
            <p className="login-error" role="alert">
              {problem}
            </p>
          )}
          {!searching && results && results.length === 0 && (
            <p className="muted">No matches found.</p>
          )}
          {results && results.length > 0 && (
            <ul className="holding-list" aria-label={`Matches for ${label}`}>
              {results.map((item) => (
                <li key={`${item.symbol}-${item.exchange}`}>
                  <button
                    type="button"
                    className="holding-item holding-choice"
                    onClick={() => choose(item)}
                  >
                    <InstrumentLabel instrument={item} />
                  </button>
                </li>
              ))}
            </ul>
          )}
        </div>
      )}
    </div>
  );
}
