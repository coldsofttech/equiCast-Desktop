import './AllocationCards.css';
import { useEffect, useState } from 'react';
import { CagrCard } from '../../../../charts/cagr/CagrCard.jsx';
import { HoldingsHeatmap } from '../../../../shared/components/HoldingsHeatmap/HoldingsHeatmap.jsx';
import { SectorAllocation } from '../../../../shared/components/SectorAllocation/SectorAllocation.jsx';

/** @typedef {import('../../../../api/accounts/pieAllocation.js').Weight} Weight */
/** @typedef {import('../../../../api/accounts/pieAllocation.js').SectorWeight} SectorWeight */

/**
 * How a pie's or an account's value is spread: by sector, then asset class beside market cap, then
 * its growth and a heatmap of its holdings. An allocation card with nothing to show is left out.
 * @param {object} props
 * @param {string} props.scope Tells the growth card apart, such as `pie-3`.
 * @param {string} props.subject What the cards describe, such as `pie`, for the growth note.
 * @param {{
 *   sectors: () => Promise<{sectors: SectorWeight[]}>,
 *   assets: () => Promise<{items: Weight[]}>,
 *   caps: () => Promise<{items: Weight[]}>,
 *   cagr: () => Promise<{cagr: Record<number, number | null>}>,
 * }} props.loaders Fetches each card; they must change identity to reload.
 * @param {import('../../../../shared/components/HoldingsHeatmap/buildTiles.js').HeatmapHolding[]} [props.holdings]
 * @param {Record<string, {name: string, icon_url: string}>} [props.instruments]
 * @param {(amount: number) => string} [props.money]
 */
export function AllocationCards({
  scope,
  subject,
  loaders,
  holdings = [],
  instruments = {},
  money = String,
}) {
  const [sectors, setSectors] = useState(/** @type {SectorWeight[]} */ ([]));
  const [assets, setAssets] = useState(/** @type {Weight[]} */ ([]));
  const [caps, setCaps] = useState(/** @type {Weight[]} */ ([]));

  useEffect(() => {
    let current = true;
    /**
     * @template T
     * @param {Promise<T>} request
     * @param {(value: T) => void} set
     * @param {T} empty
     */
    const load = (request, set, empty) =>
      request.then((value) => current && set(value)).catch(() => current && set(empty));
    load(loaders.sectors(), (a) => setSectors(a.sectors), { sectors: [] });
    load(loaders.assets(), (a) => setAssets(a.items), { items: [] });
    load(loaders.caps(), (a) => setCaps(a.items), { items: [] });
    return () => {
      current = false;
    };
  }, [loaders]);

  return (
    <>
      {sectors.length > 0 && <SectorAllocation sectors={sectors} />}
      {(assets.length > 0 || caps.length > 0) && (
        <div className="pie-allocations__row">
          {assets.length > 0 && <SectorAllocation title="Asset allocation" sectors={assets} />}
          {caps.length > 0 && <SectorAllocation title="Market cap allocation" sectors={caps} />}
        </div>
      )}
      <CagrCard
        symbol={scope}
        load={loaders.cagr}
        note={`Compound annual growth rate over each trailing window, price return excluding dividends, blending each holding of the ${subject} by its current value.`}
      />
      <HoldingsHeatmap holdings={holdings} instruments={instruments} money={money} />
    </>
  );
}
