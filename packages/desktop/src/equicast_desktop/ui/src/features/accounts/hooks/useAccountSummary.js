import { useEffect, useState } from 'react';
import { getAccountSummary } from '../../../api/accounts/index.js';

/**
 * The account's realised profit and today's change, fetched again whenever `tick` goes up.
 *
 * @param {number} userId
 * @param {number} accountId
 * @param {number} tick
 * @returns {import('./usePieSummary.js').PieSummary | null} Null until the first answer; the last
 *   answer is kept if a refresh fails.
 */
export function useAccountSummary(userId, accountId, tick) {
  const [summary, setSummary] = useState(
    /** @type {import('./usePieSummary.js').PieSummary | null} */ (null),
  );
  useEffect(() => {
    let current = true;
    getAccountSummary(userId, accountId)
      .then((found) => current && setSummary({ ...found, updated: new Date() }))
      .catch(() => undefined);
    return () => {
      current = false;
    };
  }, [userId, accountId, tick]);
  return summary;
}
