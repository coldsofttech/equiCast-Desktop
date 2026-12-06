import { useCallback, useEffect, useState } from 'react';
import { listTransactions } from '../../../../api/accounts/index.js';

export const PAGE_SIZE = 5;

/**
 * @typedef {{ id: number, trade_date: string, side: string, quantity: number, price: number,
 *   currency: string, fx_rate: number | null, cost_price: number, total_value: number,
 *   pie_id: number, pie_name: string, opening: boolean, balance: number, realised: number | null, edited_at: string | null,
 *   original: { trade_date: string, side: string, quantity: number, price: number,
 *     fx_rate: number | null } | null }} Transaction
 */

/**
 * One page at a time of a holding's trades in an account, filtered by side and sorted.
 * @param {number | undefined} userId
 * @param {number | undefined} accountId
 * @param {string} symbol
 */
export function useTransactions(userId, accountId, symbol) {
  const [page, setPage] = useState(1);
  const [side, setSide] = useState('');
  const [sort, setSort] = useState({ key: 'date', ascending: false });
  const [version, setVersion] = useState(0);
  const [found, setFound] = useState(
    /** @type {{ key: string, total: number, items: Transaction[], error: string } | null} */ (
      null
    ),
  );
  const key = `${userId}|${accountId}|${symbol}|${page}|${side}|${sort.key}|${sort.ascending}|${version}`;

  useEffect(() => {
    if (userId === undefined || accountId === undefined) return undefined;
    let active = true;
    listTransactions(userId, accountId, symbol, {
      page,
      size: PAGE_SIZE,
      side,
      sort: sort.key,
      ascending: sort.ascending,
    })
      .then((result) => {
        if (!active) return;
        // Deleting the last row of a page leaves it empty: step back to the one before.
        if (result.items.length === 0 && page > 1) setPage(page - 1);
        else setFound({ key, total: result.total, items: result.items, error: '' });
      })
      .catch((err) => active && setFound({ key, total: 0, items: [], error: err.message }));
    return () => {
      active = false;
    };
  }, [userId, accountId, symbol, page, side, sort, key]);

  /** @param {string} next */
  const filterSide = useCallback((next) => {
    setSide(next);
    setPage(1);
  }, []);
  /** @param {string} key Sorts by it; asking again flips the direction. */
  const sortBy = useCallback((key) => {
    setSort((was) => ({ key, ascending: was.key === key && !was.ascending }));
    setPage(1);
  }, []);
  const reload = useCallback(() => setVersion((was) => was + 1), []);
  const ready = found?.key === key;
  return {
    items: ready ? found.items : (found?.items ?? []),
    total: found?.total ?? 0,
    error: ready ? found.error : '',
    loading: !ready,
    page,
    setPage,
    side,
    filterSide,
    sort,
    sortBy,
    reload,
  };
}
