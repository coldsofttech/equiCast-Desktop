import { BsFiletypeCsv, BsMagic } from 'react-icons/bs';
import { Spotlight } from '../../../../shared/components/Spotlight/Spotlight.jsx';

/** A simple Trading 212 mark: a rounded square holding a bold "T". */
function Trading212Icon(props) {
  return (
    <svg viewBox="0 0 16 16" width="1em" height="1em" fill="currentColor" {...props}>
      <path
        fillRule="evenodd"
        d="M3 1h10a2 2 0 0 1 2 2v10a2 2 0 0 1-2 2H3a2 2 0 0 1-2-2V3a2 2 0 0 1 2-2Zm1.5 3.5v2h2.25V12h2.5V6.5h2.25v-2h-7Z"
      />
    </svg>
  );
}

const SOURCES = [
  { value: 'auto', label: 'Auto-detect', hint: 'Read the file type from its header', Icon: BsMagic },
  { value: 'generic', label: 'Generic', hint: 'equiCast CSV template', Icon: BsFiletypeCsv },
  { value: 'trading212', label: 'Trading 212', hint: 'History export', Icon: Trading212Icon },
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
