// Calls to an account's value over time, with its direct holdings and pies together.
import { request } from '../core/api.js';

/**
 * The account's worth and cost on each trading day, in the user's currency.
 * @param {number} userId
 * @param {number} accountId
 */
export const getAccountValueHistory = (userId, accountId) =>
  request(`/users/${userId}/accounts/${accountId}/value-history`);

/**
 * The account's worth and cost at each intraday bar, in the user's currency.
 * @param {number} userId
 * @param {number} accountId
 * @param {'5m' | '1h'} interval
 */
export const getAccountValueIntraday = (userId, accountId, interval) =>
  request(`/users/${userId}/accounts/${accountId}/value-history/intraday?interval=${interval}`);

/**
 * What the account's sells locked in and its change since the previous close.
 * @param {number} userId
 * @param {number} accountId
 * @returns {Promise<{ realised: number, today_change: number | null, today_pct: number | null }>}
 */
export const getAccountSummary = (userId, accountId) =>
  request(`/users/${userId}/accounts/${accountId}/summary`);
