import { useCallback, useEffect, useState } from 'react';
import {
  getPieValueHistory,
  getPieValueIntraday,
  listAccounts,
  listPies,
} from '../../../../api/accounts/index.js';
import { ValueChart } from '../../../../charts/value/ValueChart.jsx';

/** @typedef {{ id: string, label: string, group: string, icon: string | null }} CompareItem */

/**
 * Every other pie the user has, those in this account first.
 * @param {number} userId
 * @param {number} accountId
 * @param {number} pieId
 * @returns {Promise<CompareItem[]>}
 */
async function otherPies(userId, accountId, pieId) {
  const accounts = await listAccounts(userId);
  const found = await Promise.all(
    accounts.map(async (/** @type {{ id: number, name: string }} */ account) =>
      (await listPies(userId, account.id))
        .filter((/** @type {{ id: number }} */ pie) => account.id !== accountId || pie.id !== pieId)
        .map((/** @type {{ id: number, name: string, icon: string | null }} */ pie) => ({
          id: `${account.id}:${pie.id}`,
          label: pie.name,
          icon: pie.icon ?? null,
          group: account.id === accountId ? 'This account' : account.name,
        })),
    ),
  );
  return found
    .flat()
    .sort((a, b) => Number(b.group === 'This account') - Number(a.group === 'This account'));
}

/**
 * A pie's value over time against what it cost, which can be compared with another pie.
 *
 * @param {object} props
 * @param {{ id: number, currency?: string, live_refresh_minutes?: number, default_period?: string }} props.user
 * @param {number} props.accountId
 * @param {number} props.pieId
 * @param {string} props.pieName
 */
export function PieValueChart({ user, accountId, pieId, pieName }) {
  const [compareItems, setCompareItems] = useState(/** @type {CompareItem[]} */ ([]));

  useEffect(() => {
    let current = true;
    otherPies(user.id, accountId, pieId)
      .then((items) => {
        if (current) setCompareItems(items);
      })
      .catch(() => {
        // Without the list the chart simply offers no comparison.
        if (current) setCompareItems([]);
      });
    return () => {
      current = false;
    };
  }, [user.id, accountId, pieId]);

  const loadDaily = useCallback(
    () => getPieValueHistory(user.id, accountId, pieId),
    [user.id, accountId, pieId],
  );
  const loadIntraday = useCallback(
    (/** @type {'5m' | '1h'} */ interval) =>
      getPieValueIntraday(user.id, accountId, pieId, interval),
    [user.id, accountId, pieId],
  );
  const loadCompare = useCallback(
    (/** @type {string} */ id) => {
      const [otherAccount, otherPie] = id.split(':').map(Number);
      return getPieValueHistory(user.id, otherAccount, otherPie);
    },
    [user.id],
  );

  return (
    <ValueChart
      key={`${accountId}/${pieId}`}
      name={pieName}
      noun="pie"
      currency={user.currency || 'GBP'}
      loadDaily={loadDaily}
      loadIntraday={loadIntraday}
      compareItems={compareItems}
      loadCompare={loadCompare}
      refreshMinutes={user.live_refresh_minutes ?? 5}
      defaultPeriod={user.default_period ?? 'MAX'}
    />
  );
}
