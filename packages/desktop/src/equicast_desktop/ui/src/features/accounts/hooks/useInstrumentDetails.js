import { useEffect, useState } from 'react';
import { getInstrument, getStats } from '../../../api/instruments/instruments.js';

/** @typedef {{ name: string, type: string, icon: string, currency: string }} Details */

/**
 * Look up the name, type, icon and currency of each ticker, since a file only has the tickers.
 * A ticker that cannot be found stays bare.
 *
 * @param {string[]} tickers
 * @returns {Record<string, Details>}
 */
export function useInstrumentDetails(tickers) {
  const [details, setDetails] = useState(/** @type {Record<string, Details>} */ ({}));
  const key = [...new Set(tickers)].sort().join(',');

  useEffect(() => {
    let current = true;
    for (const ticker of key ? key.split(',') : []) {
      Promise.allSettled([getInstrument(ticker), getStats(ticker)]).then(([found, stats]) => {
        if (!current) return;
        const info = found.status === 'fulfilled' ? found.value : {};
        setDetails((known) => ({
          ...known,
          [ticker]: {
            name: info.name ?? '',
            type: info.quote_type ?? '',
            icon: info.icon_url ?? '',
            currency: stats.status === 'fulfilled' ? (stats.value.currency ?? '') : '',
          },
        }));
      });
    }
    return () => {
      current = false;
    };
  }, [key]);

  return details;
}
