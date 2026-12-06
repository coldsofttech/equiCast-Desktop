// Calls to a pie's value over time.
import { request } from '../core/api.js';

/**
 * The pie's worth and cost on each trading day, in the user's currency.
 * @param {number} userId
 * @param {number} accountId
 * @param {number} pieId
 */
export const getPieValueHistory = (userId, accountId, pieId) =>
  request(`/users/${userId}/accounts/${accountId}/pies/${pieId}/value-history`);

/**
 * The pie's worth and cost at each intraday bar, in the user's currency.
 * @param {number} userId
 * @param {number} accountId
 * @param {number} pieId
 * @param {'5m' | '1h'} interval
 */
export const getPieValueIntraday = (userId, accountId, pieId, interval) =>
  request(
    `/users/${userId}/accounts/${accountId}/pies/${pieId}/value-history/intraday?interval=${interval}`,
  );

/**
 * What the pie's sells locked in and its change since the previous close.
 * @param {number} userId
 * @param {number} accountId
 * @param {number} pieId
 * @returns {Promise<{ realised: number, today_change: number | null, today_pct: number | null }>}
 */
export const getPieSummary = (userId, accountId, pieId) =>
  request(`/users/${userId}/accounts/${accountId}/pies/${pieId}/summary`);
