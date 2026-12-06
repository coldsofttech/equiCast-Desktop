import { useState } from 'react';
import { BsSearch } from 'react-icons/bs';
import { Icon } from '../../icons/Icon.jsx';

/**
 * A search box that picks what to compare against: type part of a name and press Enter to list
 * the matches, each with its icon and name.
 * @param {object} props
 * @param {{ id: string, label: string, group: string, icon?: string | null }[]} props.items What can be compared.
 * @param {string} props.noun What is compared, such as `pie`.
 * @param {(item: { id: string, label: string }) => void} props.onPick Called with the chosen item.
 */
export function ValueComparePicker({ items, noun, onPick }) {
  const [query, setQuery] = useState('');
  const [results, setResults] = useState(
    /** @type {{ id: string, label: string, group: string, icon?: string | null }[] | null} */ (
      null
    ),
  );

  /** @param {import('react').FormEvent} event */
  function search(event) {
    event.preventDefault();
    const text = query.trim().toLowerCase();
    if (!text) return;
    setResults(items.filter((item) => item.label.toLowerCase().includes(text)));
  }

  return (
    <form className="chart-compare" onSubmit={search}>
      <label className="chart-compare-field">
        <BsSearch aria-hidden="true" />
        <span className="visually-hidden">Compare against another {noun}</span>
        <input
          type="search"
          placeholder={`Compare against another ${noun}…`}
          autoComplete="off"
          value={query}
          onChange={(event) => setQuery(event.target.value)}
        />
      </label>
      {results && (
        <ul className="chart-compare-menu" aria-label="Comparison results">
          {results.length === 0 && <li className="muted">No matching {noun}s found.</li>}
          {results.map((item) => (
            <li key={item.id}>
              <button
                type="button"
                onClick={() => {
                  onPick(item);
                  setResults(null);
                  setQuery('');
                }}
              >
                <span className="chart-compare-item">
                  <Icon name={item.icon ?? undefined} size={18} />
                  {item.label}
                </span>
                <span className="muted">{item.group}</span>
              </button>
            </li>
          ))}
        </ul>
      )}
    </form>
  );
}
