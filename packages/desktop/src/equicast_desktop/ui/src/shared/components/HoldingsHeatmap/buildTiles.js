/**
 * @typedef {object} HeatmapHolding
 * @property {string} symbol
 * @property {number} quantity
 * @property {number} average_price
 * @property {number | null} value
 */

/**
 * @typedef {object} Tile
 * @property {string} key
 * @property {string} label
 * @property {string} name
 * @property {string} icon
 * @property {number} value
 * @property {number} percent
 * @property {number | null} returnPct Total return since purchase, in %; null without a cost.
 * @property {number} cost
 * @property {number} shares
 * @property {string[]} members The holdings merged into an Other tile.
 */

/** Holdings under this share of the pie are merged into one Other tile. */
export const SMALL_PERCENT = 2;

/** @param {number} value @param {number} cost */
const returnOf = (value, cost) => (cost > 0 ? (value / cost - 1) * 100 : null);

/**
 * One tile per priced holding, largest first, sized by current value. When several holdings are
 * each under `SMALL_PERCENT` of the pie they are merged into an `Other` tile.
 * @param {HeatmapHolding[]} holdings
 * @param {Record<string, {name: string, icon_url: string}>} instruments
 * @returns {Tile[]}
 */
export function buildTiles(holdings, instruments) {
  const priced = holdings.filter((h) => (h.value ?? 0) > 0);
  const total = priced.reduce((sum, h) => sum + (h.value ?? 0), 0);
  if (total <= 0) return [];
  /** @type {Tile[]} */
  const tiles = priced.map((h) => {
    const value = h.value ?? 0;
    const cost = h.quantity * h.average_price;
    return {
      key: h.symbol,
      label: h.symbol,
      name: instruments[h.symbol]?.name ?? '',
      icon: instruments[h.symbol]?.icon_url ?? '',
      value,
      percent: (value / total) * 100,
      returnPct: returnOf(value, cost),
      cost,
      shares: h.quantity,
      members: [],
    };
  });
  tiles.sort((a, b) => b.value - a.value || a.label.localeCompare(b.label));
  const small = tiles.filter((t) => t.percent < SMALL_PERCENT);
  if (small.length < 2) return tiles;
  const value = small.reduce((sum, t) => sum + t.value, 0);
  const cost = small.reduce((sum, t) => sum + t.cost, 0);
  const other = {
    key: 'other',
    label: 'Other',
    name: `${small.length} small holdings`,
    icon: '',
    value,
    percent: (value / total) * 100,
    returnPct: returnOf(value, cost),
    cost,
    shares: 0,
    members: small.map((t) => t.label),
  };
  return [...tiles.filter((t) => t.percent >= SMALL_PERCENT), other].sort(
    (a, b) => b.value - a.value,
  );
}
