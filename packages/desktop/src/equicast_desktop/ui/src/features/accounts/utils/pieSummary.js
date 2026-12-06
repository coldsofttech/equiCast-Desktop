import { formatMoneyCompact } from '../../../utils/format.js';

const HIDDEN = '••••••';

/**
 * @typedef {{ symbol: string, quantity: number, average_price: number, value: number | null,
 *   actual_pct: number | null }} StatHolding
 * @typedef {{ symbol: string, pct: number }} Mark
 */

/**
 * The pie's totals and its standout holdings, worked out from its holdings.
 *
 * @param {StatHolding[]} holdings
 */
export function pieStats(holdings) {
  const value = holdings.reduce((sum, item) => sum + (item.value ?? 0), 0);
  const invested = holdings.reduce((sum, item) => sum + item.quantity * item.average_price, 0);
  const profit = value - invested;
  const returns = holdings.flatMap((item) => {
    const cost = item.quantity * item.average_price;
    return item.value === null || cost <= 0
      ? []
      : [{ symbol: item.symbol, pct: ((item.value - cost) / cost) * 100 }];
  });
  const byReturn = [...returns].sort((a, b) => b.pct - a.pct);
  const weights = holdings.flatMap((item) =>
    item.actual_pct === null ? [] : [{ symbol: item.symbol, pct: item.actual_pct }],
  );
  return {
    value,
    invested,
    profit,
    profitPct: invested > 0 ? (profit / invested) * 100 : 0,
    count: holdings.filter((item) => item.quantity > 0).length,
    best: /** @type {Mark | undefined} */ (byReturn[0]),
    worst: /** @type {Mark | undefined} */ (byReturn.length > 1 ? byReturn.at(-1) : undefined),
    top: weights.sort((a, b) => b.pct - a.pct)[0],
  };
}

/**
 * The pie's figures as the items of a summary strip, matching a holding's.
 *
 * @param {ReturnType<typeof pieStats>} stats
 * @param {import('../hooks/usePieSummary.js').PieSummary | null} summary
 * @param {string} currency
 * @param {boolean} hidden Whether balances are hidden.
 * @returns {import('../../../shared/components/SummaryStrip/SummaryStrip.jsx').SummaryItem[]}
 */
export function pieSummaryItems(stats, summary, currency, hidden) {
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
  const today = summary?.today_change ?? null;
  return [
    { label: 'Total value', value: money(stats.value), short: compact(stats.value) },
    { label: 'Invested', value: money(stats.invested), short: compact(stats.invested) },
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
      value: `${signed(stats.profit)}${money(Math.abs(stats.profit))}`,
      short: `${signed(stats.profit)}${compact(Math.abs(stats.profit))}`,
      pct: hidden ? '••••' : `${signed(stats.profit)}${Math.abs(stats.profitPct).toFixed(1)}%`,
      profit: stats.profit,
    },
    { label: 'Income / dividends', value: money(0) },
  ];
}
