import { useCallback, useEffect, useState } from 'react';
import {
  listAccounts,
  listHoldings,
  listPieHoldings,
  listPies,
} from '../../../../api/accounts/index.js';
import { accountRow, pieRow } from './ownedShares.js';

/**
 * Where a user holds a symbol: directly in an account or inside one of its pies.
 * @param {number | undefined} userId
 * @param {string} symbol
 * @returns {{ rows: import('./ownedShares.js').OwnedRow[], reload: () => void }}
 */
export function useOwnedShares(userId, symbol) {
  const [found, setFound] = useState(
    /** @type {{ key: string, rows: import('./ownedShares.js').OwnedRow[] } | null} */ (null),
  );
  const [version, setVersion] = useState(0);
  const key = `${userId}|${symbol}`;
  const same = (/** @type {string} */ a, /** @type {string} */ b) => a.toLowerCase() === b.toLowerCase();

  useEffect(() => {
    if (userId === undefined) return undefined;
    let active = true;
    const ofAccount = async (/** @type {{ id: number, name: string }} */ account) => {
      const [holdings, pies] = await Promise.all([
        listHoldings(userId, account.id),
        listPies(userId, account.id),
      ]);
      const direct = holdings
        .filter((held) => same(held.ticker, symbol) && held.quantity > 0)
        .map((held) => accountRow(account, held));
      const inPies = await Promise.all(
        pies.map(async (pie) => {
          const held = (await listPieHoldings(userId, account.id, pie.id)).find(
            (item) => same(item.symbol, symbol) && item.quantity > 0,
          );
          return held ? [pieRow(account, pie, held)] : [];
        }),
      );
      return [...direct, ...inPies.flat()];
    };
    listAccounts(userId)
      .then((accounts) => Promise.all(accounts.map(ofAccount)))
      .then((groups) => {
        if (active) setFound({ key, rows: groups.flat() });
      })
      .catch(() => {
        if (active) setFound({ key, rows: [] });
      });
    return () => {
      active = false;
    };
  }, [userId, symbol, key, version]);

  const reload = useCallback(() => setVersion((was) => was + 1), []);
  return { rows: found?.key === key ? found.rows : [], reload };
}
