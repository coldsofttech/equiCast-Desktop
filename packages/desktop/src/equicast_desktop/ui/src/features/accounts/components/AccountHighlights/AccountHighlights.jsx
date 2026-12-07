import '../PieHighlights/PieHighlights.css';
import { profitClass } from '../../../../utils/profit.js';

/**
 * A line under the summary with how many pies and direct holdings the account has, its best and
 * worst holding and pie, its largest weight and what its sells have realised against what is
 * still unrealised.
 *
 * @param {object} props
 * @param {ReturnType<typeof import('../../utils/accountSummary.js').accountStats>} props.stats
 * @param {number} props.profit The account's unrealised profit.
 * @param {number | null} props.realised Null until the summary has loaded.
 * @param {boolean} props.hidden Whether balances are hidden.
 * @param {(amount: number) => string} props.money
 */
export function AccountHighlights({ stats, profit, realised, hidden, money }) {
  const { best, worst, bestPie, worstPie, top } = stats;
  /** @param {number} amount */
  const amount = (amount) => (hidden ? '••••' : money(amount));
  /** @param {import('../../utils/accountSummary.js').Mark} mark */
  const mark = (mark) => (
    <>
      <strong>{mark.name}</strong>{' '}
      <span className={profitClass(mark.pct, '')}>
        {mark.pct >= 0 ? '+' : '-'}
        {Math.abs(mark.pct).toFixed(1)}%
      </span>
    </>
  );
  return (
    <ul className="pie-highlights muted" aria-label="Account highlights">
      <li>
        <strong>{stats.pies}</strong> {stats.pies === 1 ? 'pie' : 'pies'} ·{' '}
        <strong>{stats.direct}</strong> direct {stats.direct === 1 ? 'holding' : 'holdings'}
      </li>
      {best && <li>Best {mark(best)}</li>}
      {worst && <li>Worst {mark(worst)}</li>}
      {bestPie && <li>Best pie {mark(bestPie)}</li>}
      {worstPie && <li>Worst pie {mark(worstPie)}</li>}
      {top && (
        <li>
          Top weight <strong>{top.name}</strong> {top.pct.toFixed(1)}%
        </li>
      )}
      {realised !== null && (
        <li>
          Realised <strong>{amount(realised)}</strong> · Unrealised <strong>{amount(profit)}</strong>
        </li>
      )}
    </ul>
  );
}
