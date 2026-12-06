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
