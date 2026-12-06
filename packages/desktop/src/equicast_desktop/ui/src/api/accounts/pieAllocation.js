// Calls to how a pie's value is spread across sectors.
import { request } from '../core/api.js';

/**
 * @typedef {{name: string, value: number, percent: number}} Weight
 * @typedef {Weight & {industries: Weight[]}} SectorWeight
 */

/**
 * The pie's current value spread across sectors and their industries, in the user's currency.
 * @param {number} userId
 * @param {number} accountId
 * @param {number} pieId
 * @returns {Promise<{total: number, sectors: SectorWeight[]}>}
 */
export const getPieSectorAllocation = (userId, accountId, pieId) =>
  request(`/users/${userId}/accounts/${accountId}/pies/${pieId}/sector-allocation`);
