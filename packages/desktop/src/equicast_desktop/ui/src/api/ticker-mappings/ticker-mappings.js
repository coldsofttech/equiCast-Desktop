// Calls to a user's ticker mappings: the market symbol chosen for a broker's ticker.
import { request } from '../core/api.js';

/**
 * The user's mappings, optionally only those whose ticker, ISIN or symbol has `query`.
 * @param {number} userId
 * @param {string} [query]
 */
export const listTickerMappings = (userId, query = '') =>
  request(`/users/${userId}/ticker-mappings${query ? `?q=${encodeURIComponent(query)}` : ''}`);

/**
 * Point a mapping at another symbol. Holdings already imported are not changed.
 * @param {number} userId
 * @param {number} mappingId
 * @param {string} symbol
 */
export const updateTickerMapping = (userId, mappingId, symbol) =>
  request(`/users/${userId}/ticker-mappings/${mappingId}`, {
    method: 'PUT',
    body: JSON.stringify({ symbol }),
  });

/**
 * Forget a mapping. Holdings already imported are not changed.
 * @param {number} userId
 * @param {number} mappingId
 */
export const deleteTickerMapping = (userId, mappingId) =>
  request(`/users/${userId}/ticker-mappings/${mappingId}`, { method: 'DELETE' });
