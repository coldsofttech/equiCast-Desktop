import { BsFiletypeCsv, BsGraphUpArrow, BsMagic } from 'react-icons/bs';
import { Spotlight } from '../../../../shared/components/Spotlight/Spotlight.jsx';

const SOURCES = [
  { value: 'auto', label: 'Auto-detect', hint: 'Read the file type from its header', Icon: BsMagic },
  { value: 'generic', label: 'Generic', hint: 'equiCast CSV template', Icon: BsFiletypeCsv },
  { value: 'trading212', label: 'Trading 212', hint: 'History export', Icon: BsGraphUpArrow },
];

/**
 * A spotlight asking what kind of file is being imported.
 *
 * @param {object} props
 * @param {boolean} props.open
 * @param {(source: string) => void} props.onSelect
 * @param {() => void} props.onClose
 */
export function ImportSourcePicker({ open, onSelect, onClose }) {
  return (
    <Spotlight open={open} label="Choose file type" onClose={onClose}>
      <div className="spotlight-form">
        <ul className="holding-list" aria-label="File types">
          {SOURCES.map(({ value, label, hint, Icon }, index) => (
            <li key={value}>
              <button
                type="button"
                className="holding-item holding-choice"
                data-autofocus={index === 0 ? '' : undefined}
                onClick={() => onSelect(value)}
              >
                <Icon aria-hidden="true" />
                <span>
                  {label} <span className="muted">{hint}</span>
                </span>
              </button>
            </li>
          ))}
        </ul>
      </div>
    </Spotlight>
  );
}
