import { formatMoneyCompact } from '../../../../utils/format.js';

const HIDDEN = '••••••';
const APPROXIMATE = "Worked out at today's exchange rate, not the rate when it was bought.";

/**
 * @param {string} currency
 * @returns {(amount: number) => string}
 */
function formatter(currency) {
  const format = new Intl.NumberFormat(undefined, {
    style: 'currency',
    currency,
    currencyDisplay: 'narrowSymbol',
  });
  return (amount) => format.format(amount);
}

/**
 * The figures of a holding in one account, as the items of a summary strip.
 *
 * @param {import('../OwnedShares/ownedShares.js').HoldingAccount} holding
 * @param {string} currency The user's currency.
 * @param {boolean} hidden Whether balances are hidden.
 * @returns {import('../../../../shared/components/SummaryStrip/SummaryStrip.jsx').SummaryItem[]}
 */
export function holdingSummary(holding, currency, hidden) {
  const money = formatter(currency || 'GBP');
  const compact = (/** @type {number} */ amount) => formatMoneyCompact(amount, currency || 'GBP');
  const hasBase = Boolean(holding.baseCurrency) && holding.basePrice !== null;
  const base = hasBase ? formatter(holding.baseCurrency) : null;
  const show = (/** @type {string} */ text) => (hidden ? HIDDEN : text);
  const cost = holding.quantity * holding.averagePrice;
  const sign = holding.profit > 0 ? '+' : holding.profit < 0 ? '-' : '';
  const baseNote = holding.baseApproximate ? APPROXIMATE : undefined;
  const baseCost = holding.baseCost ?? 0;
  const baseValue = holding.quantity * (holding.basePrice ?? 0);
  return [
    {
      label: 'Total value',
      value: show(money(holding.value)),
      short: show(compact(holding.value)),
      sub: base ? show(base(baseValue)) : undefined,
      subWideOnly: true,
    },
    {
      label: 'Invested',
      value: show(money(cost)),
      short: show(compact(cost)),
      sub: base ? show(base(baseCost)) : undefined,
      subWideOnly: true,
      title: baseNote,
    },
    { label: 'Shares', value: show(String(holding.quantity)) },
    {
      label: 'Avg price',
      value: show(money(holding.averagePrice)),
      short: show(compact(holding.averagePrice)),
      sub: base && holding.baseAveragePrice !== null ? show(base(holding.baseAveragePrice)) : undefined,
      subWideOnly: true,
      title: baseNote,
    },
    {
      label: 'Profit / loss',
      value: show(`${sign}${money(Math.abs(holding.profit))}`),
      short: show(`${sign}${compact(Math.abs(holding.profit))}`),
      pct: hidden ? '••••' : `${sign}${Math.abs(holding.profitPct).toFixed(1)}%`,
      sub: base ? show(`${sign}${base(Math.abs(baseValue - baseCost))}`) : undefined,
      profit: holding.profit,
      subWideOnly: true,
      title: baseNote,
    },
    { label: 'Income / dividends', value: show(money(0)) },
  ];
}
