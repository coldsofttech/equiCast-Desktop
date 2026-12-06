/**
 * @typedef {object} OwnedRow
 * @property {string} key
 * @property {number} accountId
 * @property {string} accountName
 * @property {number | null} pieId Null for a holding kept directly in the account.
 * @property {string} pieName
 * @property {number} quantity
 * @property {number} averagePrice In the user's currency.
 * @property {number | null} listingAveragePrice In the market's currency, when it differs.
 * @property {string} listingCurrency
 * @property {number} invested In the user's currency.
 * @property {number} value In the user's currency.
 * @property {number} profit
 * @property {number} profitPct
 * @property {boolean} approximate
 * @property {number | null} price Latest price in the user's currency.
 * @property {number | null} basePrice Latest price in the market's currency.
 * @property {number | null} baseCost Cost in the market's currency.
 */

/**
 * @typedef {{ id: number, name: string, averagePrice: number, quantity: number, price: number | null,
 *   value: number, profit: number, profitPct: number, baseCurrency: string, basePrice: number | null,
 *   baseAveragePrice: number | null, baseCost: number | null, baseApproximate: boolean }} HoldingAccount
 */

/** The columns that can be sorted, with how each reads its value from a row. */
export const COLUMNS = {
  source: (/** @type {OwnedRow} */ row) => `${row.accountName} ${row.pieName}`.toLowerCase(),
  quantity: (/** @type {OwnedRow} */ row) => row.quantity,
  listing: (/** @type {OwnedRow} */ row) => row.listingAveragePrice ?? row.averagePrice,
  average: (/** @type {OwnedRow} */ row) => row.averagePrice,
  invested: (/** @type {OwnedRow} */ row) => row.invested,
  value: (/** @type {OwnedRow} */ row) => row.value,
  profit: (/** @type {OwnedRow} */ row) => row.profit,
};

/**
 * A holding of an account, as a row.
 * @param {{ id: number, name: string }} account
 * @param {any} held A holding as the API returns it.
 * @returns {OwnedRow}
 */
export function accountRow(account, held) {
  return {
    key: `account-${account.id}`,
    accountId: account.id,
    accountName: account.name,
    pieId: null,
    pieName: '',
    quantity: held.quantity,
    averagePrice: held.average_price,
    listingAveragePrice: held.base_average_price ?? null,
    listingCurrency: held.base_currency ?? '',
    invested: held.quantity * held.average_price,
    value: held.value,
    profit: held.profit,
    profitPct: held.profit_pct,
    approximate: held.base_approximate ?? false,
    price: held.price ?? null,
    basePrice: held.base_price ?? null,
    baseCost: held.base_cost ?? null,
  };
}

/**
 * A holding of a pie, as a row. A pie holding without a known price is worth what it cost.
 * @param {{ id: number, name: string }} account
 * @param {{ id: number, name: string }} pie
 * @param {any} held A pie holding as the API returns it.
 * @returns {OwnedRow}
 */
export function pieRow(account, pie, held) {
  const invested = held.quantity * held.average_price;
  const value = held.value ?? invested;
  return {
    key: `pie-${pie.id}`,
    accountId: account.id,
    accountName: account.name,
    pieId: pie.id,
    pieName: pie.name,
    quantity: held.quantity,
    averagePrice: held.average_price,
    listingAveragePrice: held.base_average_price ?? null,
    listingCurrency: held.base_currency ?? '',
    invested,
    value,
    profit: value - invested,
    profitPct: invested ? ((value - invested) / invested) * 100 : 0,
    approximate: held.base_approximate ?? false,
    price: held.price ?? null,
    basePrice: held.base_price ?? null,
    baseCost: held.base_cost ?? null,
  };
}

/**
 * @param {OwnedRow[]} rows
 * @param {{ key: string, ascending: boolean }} sort
 * @returns {OwnedRow[]}
 */
export function sortRows(rows, sort) {
  const read = COLUMNS[/** @type {keyof typeof COLUMNS} */ (sort.key)];
  const sign = sort.ascending ? 1 : -1;
  return [...rows].sort((a, b) => {
    const left = read(a);
    const right = read(b);
    return sign * (left < right ? -1 : left > right ? 1 : 0);
  });
}

/**
 * The totals of all rows. The average price is the blended one across them.
 * @param {OwnedRow[]} rows
 */
export function totalsOf(rows) {
  const quantity = rows.reduce((sum, row) => sum + row.quantity, 0);
  const invested = rows.reduce((sum, row) => sum + row.invested, 0);
  const value = rows.reduce((sum, row) => sum + row.value, 0);
  const profit = value - invested;
  return {
    quantity,
    invested,
    value,
    profit,
    profitPct: invested ? (profit / invested) * 100 : 0,
    averagePrice: quantity ? invested / quantity : 0,
  };
}

/**
 * The accounts that hold the symbol, in the order they appear under Accounts, each with its direct
 * holding and its pies' holdings added together.
 * @param {OwnedRow[]} rows
 * @returns {HoldingAccount[]}
 */
export function accountsOf(rows) {
  /** @type {Map<number, OwnedRow[]>} */
  const byAccount = new Map();
  for (const row of rows) byAccount.set(row.accountId, [...(byAccount.get(row.accountId) ?? []), row]);
  return [...byAccount.values()].map((group) => {
    const { quantity, invested, value, profit, profitPct } = totalsOf(group);
    const baseCosts = group.map((row) => row.baseCost);
    const baseCost = baseCosts.every((cost) => cost !== null)
      ? baseCosts.reduce((sum, cost) => sum + (cost ?? 0), 0)
      : null;
    return {
      id: group[0].accountId,
      name: group[0].accountName,
      averagePrice: quantity ? invested / quantity : 0,
      quantity,
      price: group.find((row) => row.price !== null)?.price ?? null,
      value,
      profit,
      profitPct,
      baseCurrency: group.find((row) => row.listingCurrency)?.listingCurrency ?? '',
      basePrice: group.find((row) => row.basePrice !== null)?.basePrice ?? null,
      baseAveragePrice: baseCost !== null && quantity ? baseCost / quantity : null,
      baseCost,
      baseApproximate: group.some((row) => row.approximate),
    };
  });
}
