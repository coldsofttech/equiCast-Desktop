/** @typedef {{ key: string, descending: boolean }} HoldingSort */

export const HOLDING_SORT_OPTIONS = [
  { value: 'alphabetical', label: 'Alphabetical' },
  { value: 'value', label: 'Total value' },
  { value: 'profit', label: 'Profit/loss (amount)' },
  { value: 'profit_pct', label: 'Profit/loss (%)' },
];

/** @type {HoldingSort} */
export const DEFAULT_HOLDING_SORT = { key: 'value', descending: true };

const STORAGE_KEY = 'equicast.holdingSort';
export const PIE_SORT_STORAGE_KEY = 'equicast.pieSort';

/** The saved sort, or the default when nothing valid is stored. */
export function loadHoldingSort(storageKey = STORAGE_KEY) {
  try {
    const saved = JSON.parse(localStorage.getItem(storageKey) ?? 'null');
    if (
      saved &&
      HOLDING_SORT_OPTIONS.some((option) => option.value === saved.key) &&
      typeof saved.descending === 'boolean'
    ) {
      return { key: saved.key, descending: saved.descending };
    }
  } catch {
    // Unreadable storage falls back to the default.
  }
  return DEFAULT_HOLDING_SORT;
}

/** @param {HoldingSort} sort */
export function saveHoldingSort(sort, storageKey = STORAGE_KEY) {
  try {
    localStorage.setItem(storageKey, JSON.stringify(sort));
  } catch {
    // The sort still applies for this visit.
  }
}

/**
 * The sort after choosing an option: the active one flips, a new one starts in its natural
 * direction (A to Z for names, highest first for figures).
 *
 * @param {HoldingSort} current
 * @param {string} key
 * @returns {HoldingSort}
 */
export function chooseHoldingSort(current, key) {
  if (current.key === key) return { key, descending: !current.descending };
  return { key, descending: key !== 'alphabetical' };
}

/**
 * @template {{ name: string, ticker: string, value: number, profit: number, profit_pct: number,
 *   price: number | null }} T
 * @param {T[]} holdings
 * @param {HoldingSort} sort
 * @returns {T[]}
 */
export function sortHoldings(holdings, sort) {
  const direction = sort.descending ? -1 : 1;
  /** @param {T} holding */
  const label = (holding) => (holding.name || holding.ticker).toLowerCase();
  return [...holdings].sort((a, b) => {
    if (sort.key === 'alphabetical') return direction * label(a).localeCompare(label(b));
    // Holdings still waiting for a price have no profit yet, so they go last either way.
    if (sort.key !== 'value' && (a.price == null) !== (b.price == null)) {
      return a.price == null ? 1 : -1;
    }
    const field = /** @type {'value' | 'profit' | 'profit_pct'} */ (sort.key);
    return direction * (a[field] - b[field]) || label(a).localeCompare(label(b));
  });
}
