import './SummaryStrip.css';
import { useOverflow } from '../../../hooks/useOverflow.js';
import { profitClass } from '../../../utils/profit.js';

/**
 * @typedef {{ label: string, value: string, sub?: string, pct?: string, profit?: number,
 *   title?: string, subWideOnly?: boolean, short?: string }} SummaryItem
 * `short` replaces `value` when the figure does not fit.
 */

/**
 * A row of figures under a page heading: the first is the large one, the rest sit beside it.
 *
 * @param {object} props
 * @param {SummaryItem[]} props.items
 * @param {boolean} [props.compact] Smaller figures, for a row with many of them.
 */
export function SummaryStrip({ items, compact = false }) {
  const [hero, ...stats] = items;
  return (
    <dl
      className={compact ? 'account-summary account-summary-compact' : 'account-summary'}
      style={{ gridTemplateColumns: `auto repeat(${stats.length}, minmax(0, 1fr))` }}
    >
      <Stat item={hero} hero />
      {stats.map((item) => (
        <Stat item={item} key={item.label} />
      ))}
    </dl>
  );
}

/** @param {{ item: SummaryItem, hero?: boolean }} props */
function Stat({ item, hero = false }) {
  const [ref, tight] = useOverflow(`${item.value} ${item.pct ?? ''}`);
  // The large first figure sits in a column as wide as itself, so it never runs out of room.
  const short = tight && !hero && item.short !== undefined;
  return (
    <div className={hero ? 'account-summary-hero' : 'account-summary-stat'}>
      <dt>{item.label}</dt>
      <dd
        ref={ref}
        className={
          hero
            ? 'account-summary-value'
            : item.profit === undefined
              ? 'account-summary-figure'
              : profitClass(item.profit, 'account-summary-figure')
        }
        title={short ? item.value : item.title}
      >
        {short ? item.short : item.value}
        {item.pct && <span className="account-summary-pct">{item.pct}</span>}
        {item.sub && (
          <span
            className={
              item.subWideOnly
                ? 'account-summary-sub account-summary-sub-wide'
                : 'account-summary-sub'
            }
          >
            {item.sub}
          </span>
        )}
      </dd>
    </div>
  );
}
