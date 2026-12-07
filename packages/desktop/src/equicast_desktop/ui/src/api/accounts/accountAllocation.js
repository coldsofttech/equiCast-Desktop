// Calls to how an account's value is spread, with its direct holdings and pies together.
import { request } from '../core/api.js';

/** @typedef {import('./pieAllocation.js').SectorWeight} SectorWeight */
/** @typedef {import('./pieAllocation.js').Allocation} Allocation */

/**
 * The account's current value spread across sectors and their industries.
 * @param {number} userId
 * @param {number} accountId
 * @returns {Promise<{total: number, sectors: SectorWeight[]}>}
 */
export const getAccountSectorAllocation = (userId, accountId) =>
  request(`/users/${userId}/accounts/${accountId}/sector-allocation`);

/**
 * The account's current value spread across asset classes.
 * @param {number} userId
 * @param {number} accountId
 * @returns {Promise<Allocation>}
 */
export const getAccountAssetAllocation = (userId, accountId) =>
  request(`/users/${userId}/accounts/${accountId}/asset-allocation`);

/**
 * The account's current value spread across market cap bands.
 * @param {number} userId
 * @param {number} accountId
 * @returns {Promise<Allocation>}
 */
export const getAccountMarketCapAllocation = (userId, accountId) =>
  request(`/users/${userId}/accounts/${accountId}/market-cap-allocation`);

/**
 * The account's compound annual growth over each trailing window, in years.
 * @param {number} userId
 * @param {number} accountId
 * @returns {Promise<{cagr: Record<number, number | null>}>}
 */
export const getAccountCagr = (userId, accountId) =>
  request(`/users/${userId}/accounts/${accountId}/cagr`);
