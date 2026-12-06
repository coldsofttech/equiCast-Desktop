import './PieHighlights.css';
import { profitClass } from '../../../../utils/profit.js';

/**
 * A line under the summary with the pie's best and worst holding, its largest weight and what
 * its sells have realised against what is still unrealised.
 *
 * @param {object} props
 * @param {ReturnType<typeof import('../../utils/pieSummary.js').pieStats>} props.stats
 * @param {number | null} props.realised Null until the summary has loaded.
 * @param {boolean} props.hidden Whether balances are hidden.
 * @param {(amount: number) => string} props.money
 */
export function PieHighlights({ stats, realised, hidden, money }) {
  const { best, worst, top } = stats;
  /** @param {number} amount */
  const amount = (amount) => (hidden ? '••••' : money(amount));
  /** @param {import('../../utils/pieSummary.js').Mark} mark */
  const mark = (mark) => (
    <>
      <strong>{mark.symbol}</strong>{' '}
      <span className={profitClass(mark.pct, '')}>
        {mark.pct >= 0 ? '+' : '-'}
        {Math.abs(mark.pct).toFixed(1)}%
      </span>
    </>
  );
  if (!best && !top && realised === null) return null;
  return (
    <ul className="pie-highlights muted" aria-label="Pie highlights">
      {best && <li>Best {mark(best)}</li>}
      {worst && <li>Worst {mark(worst)}</li>}
      {top && (
        <li>
          Top weight <strong>{top.symbol}</strong> {top.pct.toFixed(1)}%
        </li>
      )}
      {realised !== null && (
        <li>
          Realised <strong>{amount(realised)}</strong> · Unrealised{' '}
          <strong>{amount(stats.profit)}</strong>
        </li>
      )}
    </ul>
  );
}
