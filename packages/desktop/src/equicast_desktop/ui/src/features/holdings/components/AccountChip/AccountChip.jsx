import './AccountChip.css';
import { useId, useState } from 'react';
import { BsChevronDown } from 'react-icons/bs';

/**
 * The account that owns a holding as a badge. With several owning accounts it opens a list to
 * choose which one to show. Render it inside a wrapping flex row of badges.
 * @param {object} props
 * @param {{ id: number, name: string }[]} props.accounts
 * @param {number | null} props.selectedId The chosen account; the first one when unset or unknown.
 * @param {(id: number) => void} props.onSelect Called with the account picked from the list.
 */
export function AccountChip({ accounts, selectedId, onSelect }) {
  const listId = useId();
  const [open, setOpen] = useState(false);

  if (accounts.length === 0) return null;
  const selected = accounts.find((account) => account.id === selectedId) ?? accounts[0];
  if (accounts.length === 1) return <span className="chip account-chip">{selected.name}</span>;

  return (
    <span className="account-chip-wrap">
      <button
        type="button"
        className="chip account-chip account-chip--button"
        aria-expanded={open}
        aria-controls={listId}
        aria-label={`Account: ${selected.name}`}
        onClick={() => setOpen((was) => !was)}
      >
        {selected.name}
        <BsChevronDown className="account-chip-caret" aria-hidden="true" />
      </button>
      {open && (
        <ul id={listId} className="account-chip-list" aria-label="Accounts holding this">
          {accounts.map((account) => (
            <li key={account.id}>
              <button
                type="button"
                aria-current={account.id === selected.id}
                onClick={() => {
                  onSelect(account.id);
                  setOpen(false);
                }}
              >
                {account.name}
              </button>
            </li>
          ))}
        </ul>
      )}
    </span>
  );
}
