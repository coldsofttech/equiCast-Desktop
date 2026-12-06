// Calls to a user's accounts and the holdings and pies inside them.
import { request } from '../core/api.js';

/** @param {number} userId */
export const listAccounts = (userId) => request(`/users/${userId}/accounts`);

/**
 * @param {number} userId
 * @param {{name: string, description: string, account_type: string, vendor: string, icon: string | null}} account
 */
export const createAccount = (userId, account) =>
  request(`/users/${userId}/accounts`, {
    method: 'POST',
    body: JSON.stringify(account),
  });

/**
 * @param {number} userId
 * @param {number} accountId
 */
export const getAccount = (userId, accountId) => request(`/users/${userId}/accounts/${accountId}`);

/**
 * @param {number} userId
 * @param {number} accountId
 * @param {{name: string, description: string, account_type: string, vendor: string, icon: string | null}} account
 */
export const updateAccount = (userId, accountId, account) =>
  request(`/users/${userId}/accounts/${accountId}`, {
    method: 'PUT',
    body: JSON.stringify(account),
  });

/**
 * @param {number} userId
 * @param {number} accountId
 */
export const removeAccount = (userId, accountId) =>
  request(`/users/${userId}/accounts/${accountId}`, { method: 'DELETE' });

/**
 * @param {number} userId
 * @param {number} accountId
 */
export const listHoldings = (userId, accountId) =>
  request(`/users/${userId}/accounts/${accountId}/holdings`);

/**
 * Remove a holding kept directly in an account, with its trades.
 * @param {number} userId
 * @param {number} accountId
 * @param {string} ticker
 */
export const deleteHolding = (userId, accountId, ticker) =>
  request(`/users/${userId}/accounts/${accountId}/holdings/${encodeURIComponent(ticker)}`, {
    method: 'DELETE',
  });

/**
 * @param {number} userId
 * @param {number} accountId
 * @param {{ticker: string, name: string, exchange: string, instrument_type: string, website: string}} holding
 */
export const createHolding = (userId, accountId, holding) =>
  request(`/users/${userId}/accounts/${accountId}/holdings`, {
    method: 'POST',
    body: JSON.stringify(holding),
  });

/**
 * @param {number} userId
 * @param {number} accountId
 */
export const listPies = (userId, accountId) =>
  request(`/users/${userId}/accounts/${accountId}/pies`);

/**
 * @param {number} userId
 * @param {number} accountId
 * @param {number} pieId
 */
export const listPieHoldings = (userId, accountId, pieId) =>
  request(`/users/${userId}/accounts/${accountId}/pies/${pieId}/holdings`);

/**
 * @param {number} userId
 * @param {number} accountId
 * @param {number} pieId
 * @param {{symbol: string, target_pct: number}[]} allocations
 */
export const replacePieHoldings = (userId, accountId, pieId, allocations) =>
  request(`/users/${userId}/accounts/${accountId}/pies/${pieId}/holdings`, {
    method: 'PUT',
    body: JSON.stringify({ allocations }),
  });

/**
 * Move part of an account holding into a pie.
 *
 * @param {number} userId
 * @param {number} accountId
 * @param {number} pieId
 * @param {{symbol: string, percent: number}} move
 */
export const importIntoPie = (userId, accountId, pieId, move) =>
  request(`/users/${userId}/accounts/${accountId}/pies/${pieId}/import`, {
    method: 'POST',
    body: JSON.stringify(move),
  });

/**
 * Move part of a pie holding into the account.
 *
 * @param {number} userId
 * @param {number} accountId
 * @param {number} pieId
 * @param {{symbol: string, percent: number}} move
 */
export const exportFromPie = (userId, accountId, pieId, move) =>
  request(`/users/${userId}/accounts/${accountId}/pies/${pieId}/export`, {
    method: 'POST',
    body: JSON.stringify(move),
  });

/**
 * @param {number} userId
 * @param {number} accountId
 * @param {{name: string, description: string, icon: string | null}} pie
 */
export const createPie = (userId, accountId, pie) =>
  request(`/users/${userId}/accounts/${accountId}/pies`, {
    method: 'POST',
    body: JSON.stringify(pie),
  });

/**
 * Read a file and list the positions it would write; nothing is saved until it is committed.
 *
 * @param {number} userId
 * @param {number} accountId
 * @param {{source: string, content: string}} file
 */
export const previewImport = (userId, accountId, file) =>
  request(`/users/${userId}/accounts/${accountId}/imports`, {
    method: 'POST',
    body: JSON.stringify(file),
  });

/**
 * Work a previewed import out again with the symbols chosen so far; nothing is saved.
 *
 * @param {number} userId
 * @param {string} importId
 * @param {Record<string, string>} mappings Every symbol chosen, by the ticker as the file gives it.
 * @param {Record<string, number>} [destinations] The pie id of each symbol sent into a pie.
 */
export const remapImport = (userId, importId, mappings, destinations = {}) =>
  request(`/users/${userId}/imports/${importId}/remap`, {
    method: 'POST',
    body: JSON.stringify({ mappings, destinations }),
  });

/**
 * Write a previewed import: every instrument with a symbol, or only the chosen ones.
 *
 * `mappings` sets the symbol of a ticker as the file gives it, ahead of the suggestion; the
 * symbols used are remembered for the next import.
 *
 * @param {number} userId
 * @param {string} importId
 * @param {string[] | null} tickers
 * @param {Record<string, string>} [mappings]
 * @param {Record<string, number>} [destinations] The pie id of each symbol sent into a pie
 *   instead of the account.
 */
export const commitImport = (userId, importId, tickers, mappings = {}, destinations = {}) =>
  request(`/users/${userId}/imports/${importId}/commit`, {
    method: 'POST',
    body: JSON.stringify({ tickers, mappings, destinations }),
  });

/**
 * One page of the user's confirmed imports.
 *
 * @param {number} userId
 * @param {{ sort?: string, descending?: boolean, limit?: number, offset?: number }} [page]
 */
export const listImportRuns = (userId, { sort = 'created_at', descending = true, limit = 20, offset = 0 } = {}) =>
  request(
    `/users/${userId}/import-runs?sort=${sort}&descending=${descending}&limit=${limit}&offset=${offset}`,
  );

/** The holdings an import left. */
export const listImportRunHoldings = (userId, runId) =>
  request(`/users/${userId}/import-runs/${runId}/holdings`);

/** The trades an import added. */
export const listImportRunTrades = (userId, runId) =>
  request(`/users/${userId}/import-runs/${runId}/trades`);
