import './HoldingsHeatmap.css';
import { useMemo } from 'react';
import { buildTiles } from './buildTiles.js';
import { treemap } from './treemap.js';

/** @typedef {import('./buildTiles.js').Tile} Tile */

const WIDTH = 220;
const HEIGHT = 100;
/** A return of this size, up or down, gets the strongest colour. */
const FULL_COLOR_AT = 20;

/** @param {number | null} returnPct */
function background(returnPct) {
  if (returnPct === null) return 'var(--chip-bg)';
  const strength = Math.round(18 + Math.min(Math.abs(returnPct) / FULL_COLOR_AT, 1) * 52);
  const hue = returnPct >= 0 ? 'var(--gain)' : 'var(--loss)';
  return `color-mix(in srgb, ${hue} ${strength}%, var(--chip-bg))`;
}

/** @param {number} value */
const signed = (value) => `${value >= 0 ? '+' : ''}${value.toFixed(1)}%`;

/**
 * How much of a tile's label fits, from its share of the box: everything, ticker and weight,
 * ticker alone, or nothing.
 * @param {{w: number, h: number}} rect
 */
function detail(rect) {
  if (rect.w >= 12 && rect.h >= 20) return 3;
  if (rect.w >= 8 && rect.h >= 10) return 2;
  return rect.w >= 6 && rect.h >= 6 ? 1 : 0;
}

/** @param {Tile} tile @param {(amount: number) => string} money */
function tooltip(tile, money) {
  return [
    tile.name ? `${tile.label} · ${tile.name}` : tile.label,
    `Value ${money(tile.value)} (${tile.percent.toFixed(1)}%)`,
    tile.shares ? `Shares ${tile.shares}` : '',
    tile.returnPct === null ? '' : `Total return ${signed(tile.returnPct)}`,
    tile.members.length ? tile.members.join(', ') : '',
  ]
    .filter(Boolean)
    .join('\n');
}

/**
 * A treemap of a pie's holdings: each tile's area is its share of the value and its colour the
 * total return since purchase. Small holdings are merged into one Other tile.
 * @param {object} props
 * @param {import('./buildTiles.js').HeatmapHolding[]} props.holdings
 * @param {Record<string, {name: string, icon_url: string}>} props.instruments
 * @param {(amount: number) => string} props.money
 * @param {string} [props.title]
 */
export function HoldingsHeatmap({ holdings, instruments, money, title = 'Holdings heatmap' }) {
  const rects = useMemo(
    () => treemap(buildTiles(holdings, instruments), WIDTH, HEIGHT),
    [holdings, instruments],
  );
  if (rects.length === 0) return null;
  return (
    <section className="holdings-heatmap-card profile-card" aria-label={title}>
      <h3 className="sector-allocation__title">{title}</h3>
      <div className="holdings-heatmap">
        {rects.map((rect) => {
          const { item: tile } = rect;
          const level = detail(rect);
          return (
            <div
              key={tile.key}
              className="holdings-heatmap__tile"
              style={{
                left: `${(rect.x / WIDTH) * 100}%`,
                top: `${(rect.y / HEIGHT) * 100}%`,
                width: `${(rect.w / WIDTH) * 100}%`,
                height: `${(rect.h / HEIGHT) * 100}%`,
              }}
              title={tooltip(tile, money)}
            >
              <div
                className="holdings-heatmap__body"
                style={{ background: background(tile.returnPct) }}
              >
                {level === 3 && tile.icon && (
                  <img className="holdings-heatmap__logo" src={tile.icon} alt="" />
                )}
                {level >= 1 && <span className="holdings-heatmap__ticker">{tile.label}</span>}
                {level >= 2 && (
                  <span className="holdings-heatmap__weight">{tile.percent.toFixed(1)}%</span>
                )}
                {level === 3 && tile.returnPct !== null && (
                  <span className="holdings-heatmap__return">{signed(tile.returnPct)}</span>
                )}
              </div>
            </div>
          );
        })}
      </div>
      <div className="holdings-heatmap__legend">
        <span>-{FULL_COLOR_AT}%</span>
        <span className="holdings-heatmap__scale" aria-hidden="true" />
        <span>+{FULL_COLOR_AT}%</span>
        <span>Total return · tile size is share of value</span>
      </div>
    </section>
  );
}
