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

/**
 * The pie's compound annual growth over each trailing window, in years, or null where too little
 * of its value has that much history.
 * @param {number} userId
 * @param {number} accountId
 * @param {number} pieId
 * @returns {Promise<{cagr: Record<number, number | null>}>}
 */
export const getPieCagr = (userId, accountId, pieId) =>
  request(`/users/${userId}/accounts/${accountId}/pies/${pieId}/cagr`);

/**
 * @typedef {{total: number, items: Weight[]}} Allocation
 */

/**
 * The pie's current value spread across asset classes (stocks, ETFs, funds and so on).
 * @param {number} userId
 * @param {number} accountId
 * @param {number} pieId
 * @returns {Promise<Allocation>}
 */
export const getPieAssetAllocation = (userId, accountId, pieId) =>
  request(`/users/${userId}/accounts/${accountId}/pies/${pieId}/asset-allocation`);

/**
 * The pie's current value spread across market cap bands, largest company first.
 * @param {number} userId
 * @param {number} accountId
 * @param {number} pieId
 * @returns {Promise<Allocation>}
 */
export const getPieMarketCapAllocation = (userId, accountId, pieId) =>
  request(`/users/${userId}/accounts/${accountId}/pies/${pieId}/market-cap-allocation`);
