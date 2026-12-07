/**
 * A column header that sorts by `id` when clicked.
 * @param {{
 *   id: string,
 *   sort: { key: string, ascending: boolean },
 *   onSort: (key: string) => void,
 *   numeric?: boolean,
 *   children: import('react').ReactNode,
 * }} props
 */
export function SortHead({ id, sort, onSort, numeric = false, children }) {
  const active = sort.key === id;
  return (
    <th
      scope="col"
      className={numeric ? 'num' : undefined}
      aria-sort={active ? (sort.ascending ? 'ascending' : 'descending') : 'none'}
    >
      <button type="button" className="owned-shares-sort" onClick={() => onSort(id)}>
        {children}
        <span aria-hidden="true">{active ? (sort.ascending ? '▲' : '▼') : ''}</span>
      </button>
    </th>
  );
}
