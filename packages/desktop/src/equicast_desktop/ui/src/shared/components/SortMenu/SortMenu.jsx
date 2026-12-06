import './SortMenu.css';
import { useEffect, useRef, useState } from 'react';
import { BsArrowDown, BsArrowUp, BsSortDown } from 'react-icons/bs';

/**
 * @typedef {{ value: string, label: string }} SortOption
 * @typedef {{ key: string, descending: boolean }} SortState
 */

/**
 * An icon-only button that opens a menu of sort options. Choosing the active option again flips its
 * direction.
 *
 * @param {object} props
 * @param {string} props.label Accessible name of the button, such as "Sort holdings".
 * @param {SortOption[]} props.options
 * @param {SortState} props.sort
 * @param {(key: string) => void} props.onSelect
 */
export function SortMenu({ label, options, sort, onSelect }) {
  const [open, setOpen] = useState(false);
  const rootRef = useRef(/** @type {HTMLDivElement | null} */ (null));

  useEffect(() => {
    if (!open) return undefined;
    /** @param {MouseEvent} event */
    const onPointerDown = (event) => {
      if (!rootRef.current?.contains(/** @type {Node} */ (event.target))) setOpen(false);
    };
    /** @param {KeyboardEvent} event */
    const onKeyDown = (event) => {
      if (event.key === 'Escape') setOpen(false);
    };
    document.addEventListener('mousedown', onPointerDown);
    document.addEventListener('keydown', onKeyDown);
    return () => {
      document.removeEventListener('mousedown', onPointerDown);
      document.removeEventListener('keydown', onKeyDown);
    };
  }, [open]);

  return (
    <div className="sort-menu" ref={rootRef}>
      <button
        type="button"
        className="button-outline account-add"
        aria-label={label}
        title={label}
        aria-haspopup="menu"
        aria-expanded={open}
        onClick={() => setOpen((current) => !current)}
      >
        <BsSortDown aria-hidden="true" />
      </button>
      {open && (
        <ul className="sort-menu-list" role="menu" aria-label={label}>
          {options.map((option) => {
            const active = option.value === sort.key;
            return (
              <li key={option.value} role="none">
                <button
                  type="button"
                  role="menuitemradio"
                  aria-checked={active}
                  className="sort-menu-item"
                  onClick={() => {
                    onSelect(option.value);
                    setOpen(false);
                  }}
                >
                  <span>{option.label}</span>
                  {active &&
                    (sort.descending ? (
                      <BsArrowDown aria-label="Descending" />
                    ) : (
                      <BsArrowUp aria-label="Ascending" />
                    ))}
                </button>
              </li>
            );
          })}
        </ul>
      )}
    </div>
  );
}
