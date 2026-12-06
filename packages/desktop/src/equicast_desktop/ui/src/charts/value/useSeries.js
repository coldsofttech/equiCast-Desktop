import { useEffect, useState } from 'react';

/** @typedef {import('../price/helpers/priceSeries.js').Bar} Bar */

/**
 * Loads a series of bars, again every `minutes` minutes when asked, so a live chart stays current.
 * `fetcher` may be null to load nothing, and must keep its identity between renders to avoid a
 * reload.
 * @param {(() => Promise<any>) | null} fetcher
 * @param {(body: any) => Bar[]} convert Turns the response into bars.
 * @param {number} [minutes] Minutes between reloads; 0 loads once.
 * @returns {{ bars: Bar[] | null, error: string }}
 */
export function useSeries(fetcher, convert, minutes = 0) {
  const [state, setState] = useState(
    /** @type {{ fetcher: unknown, bars: Bar[] | null, error: string }} */ ({
      fetcher: null,
      bars: null,
      error: '',
    }),
  );

  useEffect(() => {
    if (!fetcher) return undefined;
    let current = true;
    const load = () =>
      fetcher()
        .then((body) => {
          if (current) setState({ fetcher, bars: convert(body), error: '' });
        })
        .catch((err) => {
          if (current) {
            setState((previous) => ({
              fetcher,
              bars: previous.fetcher === fetcher ? previous.bars : null,
              error: err instanceof Error ? err.message : String(err),
            }));
          }
        });
    load();
    const timer = minutes > 0 ? setInterval(load, minutes * 60_000) : null;
    return () => {
      current = false;
      if (timer) clearInterval(timer);
    };
  }, [fetcher, convert, minutes]);

  // What was loaded for another fetcher is not shown while the new one loads.
  return fetcher && state.fetcher === fetcher
    ? { bars: state.bars, error: state.error }
    : { bars: null, error: '' };
}
