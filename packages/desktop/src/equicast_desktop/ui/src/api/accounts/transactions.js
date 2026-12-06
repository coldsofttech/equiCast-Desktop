// Calls to the trades of a holding in an account.
import { request } from '../core/api.js';

/**
 * @param {number} userId
 * @param {number} accountId
 * @param {string} ticker
 */
const base = (userId, accountId, ticker) =>
  `/users/${userId}/accounts/${accountId}/holdings/${encodeURIComponent(ticker)}/transactions`;

/**
 * One page of a holding's trades, newest first unless sorted, pies included.
 *
 * @param {number} userId
 * @param {number} accountId
 * @param {string} ticker
 * @param {{ page?: number, size?: number, side?: string, sort?: string, ascending?: boolean }} [query]
 */
export const listTransactions = (
  userId,
  accountId,
  ticker,
  { page = 1, size = 5, side = '', sort = 'date', ascending = false } = {},
) => {
  const query = new URLSearchParams({ page: String(page), size: String(size), sort });
  if (side) query.set('side', side);
  if (ascending) query.set('ascending', 'true');
  return request(`${base(userId, accountId, ticker)}?${query}`);
};

/**
 * @typedef {{ trade_date: string, side: string, quantity: number, price: number,
 *   fx_rate: number | null }} TransactionValues
 */

/**
 * @param {number} userId
 * @param {number} accountId
 * @param {string} ticker
 * @param {TransactionValues} values
 */
export const addTransaction = (userId, accountId, ticker, values) =>
  request(base(userId, accountId, ticker), { method: 'POST', body: JSON.stringify(values) });

/**
 * @param {number} userId
 * @param {number} accountId
 * @param {string} ticker
 * @param {number} id
 * @param {TransactionValues} values
 */
export const changeTransaction = (userId, accountId, ticker, id, values) =>
  request(`${base(userId, accountId, ticker)}/${id}`, {
    method: 'PUT',
    body: JSON.stringify(values),
  });

/**
 * @param {number} userId
 * @param {number} accountId
 * @param {string} ticker
 * @param {number} id
 */
export const deleteTransaction = (userId, accountId, ticker, id) =>
  request(`${base(userId, accountId, ticker)}/${id}`, { method: 'DELETE' });
