import { useEffect, useState } from 'react';
import { getPieSummary } from '../../../api/accounts/index.js';

/**
 * @typedef {{ realised: number, today_change: number | null, today_pct: number | null,
 *   updated: Date }} PieSummary
 */

/**
 * The pie's realised profit and today's change, fetched again whenever `tick` goes up.
 *
 * @param {number} userId
 * @param {number} accountId
 * @param {number} pieId
 * @param {number} tick
 * @returns {PieSummary | null} Null until the first answer; the last answer is kept if a refresh fails.
 */
export function usePieSummary(userId, accountId, pieId, tick) {
  const [summary, setSummary] = useState(/** @type {PieSummary | null} */ (null));
  useEffect(() => {
    let current = true;
    getPieSummary(userId, accountId, pieId)
      .then((found) => current && setSummary({ ...found, updated: new Date() }))
      .catch(() => undefined);
    return () => {
      current = false;
    };
  }, [userId, accountId, pieId, tick]);
  return summary;
}
