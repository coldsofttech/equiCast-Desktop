import './SectorAllocation.css';
import { useState } from 'react';

/** @param {number} percent */
const percentText = (percent) => `${percent.toFixed(percent >= 10 ? 0 : 1)}%`;

/**
 * @param {object} props
 * @param {string} props.name
 * @param {number} props.percent
 * @param {boolean} [props.selected]
 * @param {boolean} [props.light]
 * @param {() => void} [props.onSelect]
 */
function Row({ name, percent, selected = false, light = false, onSelect }) {
  const bar = (
    <>
      <span className="sector-allocation__name">{name}</span>
      <span className="sector-allocation__track">
        <span
          className={`sector-allocation__bar${light ? ' sector-allocation__bar--light' : ''}`}
          style={{ width: `${Math.max(percent, 1)}%` }}
        />
      </span>
      <span className="sector-allocation__percent">{percentText(percent)}</span>
    </>
  );
  return onSelect ? (
    <button
      type="button"
      className={`sector-allocation__row${selected ? ' sector-allocation__row--selected' : ''}`}
      aria-pressed={selected}
      onClick={onSelect}
    >
      {bar}
    </button>
  ) : (
    <div className="sector-allocation__row">{bar}</div>
  );
}

/**
 * A card of bars showing each group's share of a total, such as sectors, asset classes or market
 * cap bands. A group with industries can be clicked to list them. Shared by a pie and an account.
 * @param {object} props
 * @param {{name: string, percent: number, industries?: {name: string, percent: number}[]}[]} props.sectors
 *   In the order to show them.
 * @param {string} [props.title]
 */
export function SectorAllocation({ sectors, title = 'Sector allocation' }) {
  const [selected, setSelected] = useState('');
  const drill = sectors.some((sector) => sector.industries?.length);
  const open = sectors.find((sector) => sector.name === selected);
  return (
    <section className="sector-allocation profile-card" aria-label={title}>
      <h3 className="sector-allocation__title">{title}</h3>
      <div className={`sector-allocation__body${open ? ' sector-allocation__body--split' : ''}`}>
        <div className="sector-allocation__rows">
          {sectors.map((sector) => (
            <Row
              key={sector.name}
              name={sector.name}
              percent={sector.percent}
              selected={sector.name === selected}
              onSelect={drill ? () => setSelected(sector.name === selected ? '' : sector.name) : undefined}
            />
          ))}
        </div>
        {!drill ? null : open ? (
          <div className="sector-allocation__rows sector-allocation__industries">
            <p className="sector-allocation__hint">{open.name} industries</p>
            {open.industries.map((industry) => (
              <Row key={industry.name} name={industry.name} percent={industry.percent} light />
            ))}
          </div>
        ) : (
          <p className="sector-allocation__hint sector-allocation__industries">
            Click a sector to see its industry breakdown.
          </p>
        )}
      </div>
    </section>
  );
}
