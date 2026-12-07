import { SortHead } from '../SortHead/SortHead.jsx';

/** The sortable columns, in order: the sort key, its title and whether it is a number. */
const BEFORE_PIE = [
  ['date', 'Date', false],
  ['side', 'Type', false],
];
const AFTER_PIE = [
  ['quantity', 'Shares', true],
  ['balance', 'Balance', true],
  ['price', 'Avg price (market)', true],
  ['fx_rate', 'FX rate', true],
  ['cost_price', 'Avg price', true],
  ['total_value', 'Total value', true],
];

/**
 * The table header: a sortable column for each figure, plus an optional pie column.
 * @param {object} props
 * @param {boolean} props.showPie
 * @param {boolean} [props.showTicker] Whether the table has a holding column.
 * @param {{ key: string, ascending: boolean }} props.sort
 * @param {(key: string) => void} props.onSort
 */
export function TransactionHead({ showPie, showTicker = false, sort, onSort }) {
  const head = ([key, title, numeric]) => (
    <SortHead key={key} id={key} sort={sort} onSort={onSort} numeric={numeric}>
      {title}
    </SortHead>
  );
  return (
    <thead>
      <tr>
        {BEFORE_PIE.map(head)}
        {showTicker && <th>Holding</th>}
        {showPie && <th>Pie</th>}
        {AFTER_PIE.map(head)}
        <th>
          <span className="visually-hidden">Actions</span>
        </th>
      </tr>
    </thead>
  );
}
