import { formatMoneyCompact } from '../../../utils/format.js';

const HIDDEN = '••••••';

/**
 * @typedef {{ symbol: string, quantity: number, average_price: number, value: number | null }} Combined
 * @typedef {{ name: string, pct: number }} Mark
 */

/**
 * Every holding of the account in one list, a symbol held directly and in a pie, or in several
 * pies, counting once with its quantity, value and cost added up.
 *
 * @param {{ ticker: string, quantity: number, value: number, profit: number, price: number | null }[]} direct
 * @param {{ holdings: { symbol: string, quantity: number, value: number, profit: number }[] }[]} pies
 * @returns {Combined[]}
 */
export function combineHoldings(direct, pies) {
  /** @type {Map<string, { quantity: number, value: number | null, cost: number }>} */
  const merged = new Map();
  /** @param {string} symbol @param {number} quantity @param {number | null} value @param {number} cost */
  const add = (symbol, quantity, value, cost) => {
    const key = symbol.toUpperCase();
    const held = merged.get(key) ?? { quantity: 0, value: null, cost: 0 };
    merged.set(key, {
      quantity: held.quantity + quantity,
      value: value === null ? held.value : (held.value ?? 0) + value,
      cost: held.cost + cost,
    });
  };
  for (const h of direct) {
    add(h.ticker, h.quantity, h.price == null ? null : h.value, h.value - h.profit);
  }
  for (const pie of pies) {
    for (const h of pie.holdings) add(h.symbol, h.quantity, h.value, h.value - h.profit);
  }
  return [...merged].map(([symbol, { quantity, value, cost }]) => ({
    symbol,
    quantity,
    value,
    average_price: quantity > 0 ? cost / quantity : 0,
  }));
}

/**
 * The account's standout holdings and pies, worked out from what it holds.
 *
 * @param {Combined[]} holdings From `combineHoldings`.
 * @param {{ name: string, value: number, profit: number }[]} pies
 * @param {number} directCount Holdings kept straight in the account.
 */
export function accountStats(holdings, pies, directCount) {
  const total = holdings.reduce((sum, item) => sum + (item.value ?? 0), 0);
  const returns = holdings.flatMap((item) => {
    const cost = item.quantity * item.average_price;
    return item.value === null || cost <= 0
      ? []
      : [{ name: item.symbol, pct: ((item.value - cost) / cost) * 100 }];
  });
  const byReturn = [...returns].sort((a, b) => b.pct - a.pct);
  const pieReturns = pies.flatMap((pie) => {
    const cost = pie.value - pie.profit;
    return cost > 0 ? [{ name: pie.name, pct: (pie.profit / cost) * 100 }] : [];
  });
  const byPie = [...pieReturns].sort((a, b) => b.pct - a.pct);
  const weights = holdings
    .filter((item) => item.value !== null && total > 0)
    .map((item) => ({ name: item.symbol, pct: ((item.value ?? 0) / total) * 100 }))
    .sort((a, b) => b.pct - a.pct);
  return {
    count: holdings.filter((item) => item.quantity > 0).length,
    pies: pies.length,
    direct: directCount,
    best: /** @type {Mark | undefined} */ (byReturn[0]),
    worst: /** @type {Mark | undefined} */ (byReturn.length > 1 ? byReturn.at(-1) : undefined),
    bestPie: /** @type {Mark | undefined} */ (byPie[0]),
    worstPie: /** @type {Mark | undefined} */ (byPie.length > 1 ? byPie.at(-1) : undefined),
    top: /** @type {Mark | undefined} */ (weights[0]),
  };
}

/**
 * The account's figures as the items of a summary strip.
 *
 * @param {{ value: number, cost: number, profit: number, profit_pct: number, unpriced_count: number }} account
 * @param {ReturnType<typeof accountStats>} stats
 * @param {import('../hooks/usePieSummary.js').PieSummary | null} summary
 * @param {string} currency
 * @param {boolean} hidden Whether balances are hidden.
 * @returns {import('../../../shared/components/SummaryStrip/SummaryStrip.jsx').SummaryItem[]}
 */
export function accountSummaryItems(account, stats, summary, currency, hidden) {
  const format = new Intl.NumberFormat(undefined, {
    style: 'currency',
    currency,
    currencyDisplay: 'narrowSymbol',
  });
  const money = (/** @type {number} */ amount) => (hidden ? HIDDEN : format.format(amount));
  const compact = (/** @type {number} */ amount) =>
    hidden ? HIDDEN : formatMoneyCompact(amount, currency);
  /** @param {number} amount */
  const signed = (amount) => (amount < 0 ? '-' : '+');
  const pricing = account.unpriced_count > 0;
  const profit = account.profit;
  const today = summary?.today_change ?? null;
  return [
    { label: 'Value', value: money(account.value), short: compact(account.value) },
    { label: 'Invested', value: money(account.cost), short: compact(account.cost) },
    { label: 'Holdings', value: String(stats.count) },
    today === null
      ? { label: 'Today', value: '—' }
      : {
          label: 'Today',
          value: `${signed(today)}${money(Math.abs(today))}`,
          short: `${signed(today)}${compact(Math.abs(today))}`,
          pct: hidden ? '••••' : `${signed(today)}${Math.abs(summary?.today_pct ?? 0).toFixed(2)}%`,
          profit: today,
        },
    {
      label: 'Profit / loss',
      value: hidden ? HIDDEN : pricing ? 'Loading…' : `${signed(profit)}${money(Math.abs(profit))}`,
      short: hidden
        ? HIDDEN
        : pricing
          ? 'Loading…'
          : `${signed(profit)}${compact(Math.abs(profit))}`,
      pct: hidden
        ? '••••'
        : pricing
          ? ''
          : `${signed(profit)}${Math.abs(account.profit_pct).toFixed(1)}%`,
      profit: pricing ? 0 : profit,
    },
    { label: 'Income / dividends', value: money(0) },
  ];
}
