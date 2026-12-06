// Calls to an instrument's details, prices, news and events.
import { request } from '../core/api.js';
import config from '../../config/config.json';

/** @param {string} symbol A ticker. */
export const getInstrument = (symbol) =>
  request(`/market/instruments/${encodeURIComponent(symbol)}`);

/** @param {string} symbol A ticker. */
export const getCagr = (symbol) =>
  request(`/market/instruments/${encodeURIComponent(symbol)}/cagr`);

/** @param {string} symbol A ticker. */
export const getHistory = (symbol) =>
  request(`/market/instruments/${encodeURIComponent(symbol)}/history`);

/**
 * The close on or before a day, with the exchange rate when the currencies differ.
 * @param {string} symbol A ticker.
 * @param {string} date An ISO day.
 * @param {string} [currency] The instrument's currency.
 * @param {string} [to] The currency to convert to.
 * @returns {Promise<{date: string | null, close: number | null, fx_rate: number | null}>}
 */
export const getClose = (symbol, date, currency = '', to = '') => {
  const query = new URLSearchParams({ date, currency, to });
  return request(`/market/instruments/${encodeURIComponent(symbol)}/close?${query}`);
};

/** @param {string} symbol A ticker. */
export const getIntraday = (symbol, interval = config.market.intradayInterval) =>
  request(`/market/instruments/${encodeURIComponent(symbol)}/intraday?interval=${interval}`);

/** @param {string} symbol A ticker. */
export const getStats = (symbol) =>
  request(`/market/instruments/${encodeURIComponent(symbol)}/stats`);

/** @param {string} symbol A ticker. */
export const getProfile = (symbol) =>
  request(`/market/instruments/${encodeURIComponent(symbol)}/profile`);

/** @param {string} symbol A ticker. */
export const getMarketStatus = (symbol) =>
  request(`/market/instruments/${encodeURIComponent(symbol)}/market-status`);

/**
 * @param {string} symbol A ticker.
 * @param {number} minutes How often the API refreshes the price.
 */
export const getLiveQuote = (symbol, minutes) =>
  request(`/market/instruments/${encodeURIComponent(symbol)}/live?refresh_minutes=${minutes}`);

/** @param {string} symbol A ticker. */
export const getPressure = (symbol) =>
  request(`/market/instruments/${encodeURIComponent(symbol)}/pressure`);

/**
 * @param {string} symbol A ticker.
 * @param {number} days How many days back to look.
 */
export const getNews = (symbol, days) =>
  request(`/market/instruments/${encodeURIComponent(symbol)}/news?days=${days}`);

/**
 * The earnings, analyst rating changes and splits of an instrument, oldest first.
 * @param {string} symbol A ticker.
 */
export const getEvents = (symbol) =>
  request(`/market/instruments/${encodeURIComponent(symbol)}/events`);

/**
 * The dividends paid per share, oldest first, each valued in a currency at the rate on its date.
 * @param {string} symbol A ticker.
 * @param {string} currency The currency to value payments in, such as GBP.
 */
export const getDividends = (symbol, currency) =>
  request(
    `/market/instruments/${encodeURIComponent(symbol)}/dividends?currency=${encodeURIComponent(currency)}`,
  );

/** @param {string} query A ticker or name. */
export const searchMarket = (query) => request(`/market/search?q=${encodeURIComponent(query)}`);

/**
 * @param {string} query The symbol searched for.
 * @param {string} [type] What was being searched, such as ETF.
 * Returns a prefilled GitHub issue for asking the community to add it.
 */
export const getTickerRequest = (query, type) =>
  request(`/market/ticker-request?q=${encodeURIComponent(query)}${type ? `&type=${type}` : ''}`);
