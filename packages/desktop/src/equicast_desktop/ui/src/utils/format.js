import config from '../config/config.json';

const compactNumber = new Intl.NumberFormat(undefined, {
  notation: 'compact',
  maximumFractionDigits: config.format.compactDigits,
});

const compactDollars = new Intl.NumberFormat(undefined, {
  style: 'currency',
  currency: 'USD',
  notation: 'compact',
  maximumFractionDigits: config.format.compactDigits,
});

export const MINOR_UNITS = new Set(config.format.minorUnits);

/**
 * A price in the currency it is quoted in; pence and the like, and unknown codes, show the code.
 * @param {number | null | undefined} price
 * @param {string | null | undefined} currency
 */
export function formatPrice(price, currency) {
  if (price == null) return '—';
  if (currency && MINOR_UNITS.has(currency)) return `${price.toFixed(2)} ${currency}`;
  try {
    return new Intl.NumberFormat(undefined, {
      style: 'currency',
      currency: currency || 'USD',
      maximumFractionDigits:
        price < config.format.smallPriceBelow
          ? config.format.smallPriceDecimals
          : config.format.priceDecimals,
    }).format(price);
  } catch {
    return `${price.toFixed(2)} ${currency}`;
  }
}

/**
 * A size in US dollars, shortened: $2.4T, $85.3B.
 * @param {number | null | undefined} value
 */
export function formatSize(value) {
  return value == null ? '—' : compactDollars.format(value);
}

/** @param {number | null | undefined} value */
export function formatCompact(value) {
  return value == null ? '—' : compactNumber.format(value);
}

/**
 * An amount in a currency, shortened (£1.5K) for a place too narrow for the full figure.
 * @param {number} amount
 * @param {string} currency
 */
export function formatMoneyCompact(amount, currency) {
  return new Intl.NumberFormat(undefined, {
    style: 'currency',
    currency,
    currencyDisplay: 'narrowSymbol',
    notation: 'compact',
    maximumFractionDigits: config.format.compactDigits,
  }).format(amount);
}

/** @param {number} value */
export const percent = (value) => `${(value * 100).toFixed(2)}%`;
/** @param {number} value */
export const ratio = (value) => value.toFixed(2);
/** @param {number} value */
export const oneDecimal = (value) => `${(value * 100).toFixed(1)}%`;
