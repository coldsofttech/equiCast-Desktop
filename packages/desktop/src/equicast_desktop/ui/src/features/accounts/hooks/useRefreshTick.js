import { useEffect, useState } from 'react';
import config from '../../../config/config.json';

const RETRY_MS = config.polling.pricesRetryMs;

/**
 * A counter that goes up every `minutes` minutes (the Live price refresh setting), so an effect
 * that depends on it asks the API for fresh figures. While `waiting` (some price is still
 * unknown) it goes up every 3 seconds instead.
 *
 * @param {number} minutes
 * @param {boolean} waiting
 */
export function useRefreshTick(minutes, waiting) {
  const [tick, setTick] = useState(0);
  useEffect(() => {
    const timer = window.setTimeout(
      () => setTick((current) => current + 1),
      waiting ? RETRY_MS : minutes * 60_000,
    );
    return () => window.clearTimeout(timer);
  }, [tick, minutes, waiting]);
  return tick;
}
