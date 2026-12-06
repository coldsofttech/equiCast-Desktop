import './CagrCard.css';
import { useEffect, useMemo, useState } from 'react';
import { getCagr } from '../../api/instruments/index.js';
import config from '../../config/config.json';
import { useReducedMotion } from '../../hooks/useReducedMotion.js';

const PERIODS = config.charts.cagr.periods;

const COUNT_MS = config.charts.countMs;

/** @param {number} value */
function percent(value) {
  return `${value >= 0 ? '+' : ''}${(value * 100).toFixed(2)}%`;
}

/**
 * Counts from zero up to `value` once `active`, easing out; jumps straight there if motion is reduced.
 *
 * @param {number} value
 * @param {boolean} active
 * @param {number} [delay]
 */
function useCountUp(value, active, delay = 0) {
  const [shown, setShown] = useState(0);
  const reduced = useReducedMotion();

  useEffect(() => {
    if (!active || reduced) return undefined;
    /** @type {number} */
    let frame = 0;
    /** @type {number | undefined} */
    let start;
    /** @param {number} now */
    const step = (now) => {
      start ??= now;
      const progress = Math.min(Math.max((now - start - delay) / COUNT_MS, 0), 1);
      setShown(value * (1 - (1 - progress) ** 3));
      if (progress < 1) frame = requestAnimationFrame(step);
    };
    frame = requestAnimationFrame(step);
    return () => {
      cancelAnimationFrame(frame);
      setShown(0);
    };
  }, [value, active, reduced, delay]);

  if (!active) return 0;
  return reduced ? value : shown;
}

/**
 * @param {{ value: number, active: boolean, delay: number, className: string }} props
 */
function Figure({ value, active, delay, className }) {
  const shown = useCountUp(value, active, delay);
  return <span className={className}>{percent(shown)}</span>;
}

/**
 * Compound annual growth over the trailing 10, 5, 3, 2 and 1 years, as bars growing out of a
 * centre line (green up, red down) scaled to the largest figure. Loads on its own, so the page
 * header never waits for price history; windows without enough history are left out.
 *
 * `load` replaces the instrument lookup for a symbol with another source of rates, such as a pie's;
 * keep it stable (memoised), since a new one reloads the card.
 *
 * @param {{ symbol: string, priceOnly?: boolean, income?: string, rateChange?: boolean,
 *   load?: () => Promise<{cagr: Record<number, number | null>}>, note?: string }} props
 */
export function CagrCard({
  symbol,
  priceOnly = false,
  income = 'dividends',
  rateChange = false,
  load: loadRates,
  note,
}) {
  const load = useMemo(() => loadRates ?? (() => getCagr(symbol)), [loadRates, symbol]);
  /** @type {[{ symbol: string | null, rates: Record<number, number | null> | null, error: string }, Function]} */
  const [result, setResult] = useState({ symbol: null, rates: null, error: '' });
  const [revealedFor, setRevealedFor] = useState(/** @type {string | null} */ (null));

  // Results are keyed by symbol, so a symbol change shows the loading state without resetting in the effect.
  const settled = result.symbol === symbol;
  const rates = settled ? result.rates : null;
  const error = settled ? result.error : '';
  const revealed = revealedFor === symbol;

  useEffect(() => {
    let current = true;
    load()
      .then((body) => {
        if (!current) return;
        setResult({ symbol, rates: body.cagr, error: '' });
        requestAnimationFrame(() => {
          if (current) setRevealedFor(symbol);
        });
      })
      .catch((err) => {
        if (current) setResult({ symbol, rates: null, error: err.message });
      });
    return () => {
      current = false;
    };
  }, [symbol, load]);

  const rows = rates
    ? PERIODS.flatMap((years) => {
        // eslint-disable-next-line security/detect-object-injection -- `years` comes from the constant PERIODS
        const value = rates[years];
        return value == null ? [] : [{ years, value }];
      })
    : [];
  const hero = rows[0];
  const largest = Math.max(...rows.map((row) => Math.abs(row.value)), Number.EPSILON);

  return (
    <section className="cagr-card" aria-labelledby="cagr-title" aria-busy={!rates && !error}>
      <div className="cagr-head">
        <div>
          <h2 id="cagr-title" className="cagr-title">
            {rateChange ? 'Rate change' : 'CAGR'}
          </h2>
          {hero && (
            <Figure
              value={hero.value}
              active={revealed}
              delay={0}
              className={`cagr-hero ${hero.value >= 0 ? 'cagr-up-text' : 'cagr-down-text'}`}
            />
          )}
        </div>
        {hero && <span className="cagr-hero-note">per year, last {hero.years} years</span>}
      </div>
      {error && (
        <p className="login-error" role="alert">
          {error}
        </p>
      )}
      {!rates && !error && (
        <div className="cagr-skeleton" role="status">
          <span className="visually-hidden">Loading growth…</span>
          {PERIODS.map((years) => (
            <span key={years} className="cagr-skeleton-row" />
          ))}
        </div>
      )}
      {rates && rows.length === 0 && <p className="muted">Not enough price history yet.</p>}
      {rows.length > 0 && (
        <ul className="cagr-list">
          {rows.map(({ years, value }, index) => {
            const share = revealed ? (Math.abs(value) / largest) * 50 : 0;
            return (
              <li
                key={years}
                className="cagr-row"
                style={{ animationDelay: `${index * 80}ms` }}
                title={`Annualised over the last ${years} ${years === 1 ? 'year' : 'years'}`}
              >
                <span className="cagr-label">-{years}Y</span>
                <span className="cagr-track" aria-hidden="true">
                  <span
                    className={`cagr-bar ${value >= 0 ? 'cagr-up' : 'cagr-down'}`}
                    style={{ width: `${share}%`, transitionDelay: `${index * 80}ms` }}
                  />
                </span>
                <Figure
                  value={value}
                  active={revealed}
                  delay={index * 80}
                  className={`cagr-value ${value >= 0 ? 'cagr-up-text' : 'cagr-down-text'}`}
                />
              </li>
            );
          })}
        </ul>
      )}
      <p className="muted cagr-note">
        {note ??
          (rateChange
            ? 'Annualised change in the exchange rate over each trailing window.'
            : priceOnly
              ? 'Compound annual growth rate over each trailing window, price return excluding dividends.'
              : `Compound annual growth rate over each trailing window, including reinvested ${income}.`)}
      </p>
    </section>
  );
}
