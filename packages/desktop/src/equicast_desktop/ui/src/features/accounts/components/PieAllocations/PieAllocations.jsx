import './PieAllocations.css';
import { useEffect, useMemo, useState } from 'react';
import {
  getPieAssetAllocation,
  getPieCagr,
  getPieMarketCapAllocation,
  getPieSectorAllocation,
} from '../../../../api/accounts/index.js';
import { CagrCard } from '../../../../charts/cagr/CagrCard.jsx';
import { HoldingsHeatmap } from '../../../../shared/components/HoldingsHeatmap/HoldingsHeatmap.jsx';
import { SectorAllocation } from '../../../../shared/components/SectorAllocation/SectorAllocation.jsx';

/** @typedef {import('../../../../api/accounts/pieAllocation.js').Weight} Weight */

/**
 * How the pie's value is spread: by sector, then asset class beside market cap, then its growth.
 * An allocation card with nothing to show is left out.
 * @param {object} props
 * @param {{id: number}} props.user
 * @param {number} props.accountId
 * @param {number} props.pieId
 * @param {unknown} [props.refreshKey] Reloads the allocations when it changes, e.g. the holdings.
 * @param {import('../../../../shared/components/HoldingsHeatmap/buildTiles.js').HeatmapHolding[]} [props.holdings]
 * @param {Record<string, {name: string, icon_url: string}>} [props.instruments]
 * @param {(amount: number) => string} [props.money]
 */
export function PieAllocations({
  user,
  accountId,
  pieId,
  refreshKey,
  holdings = [],
  instruments = {},
  money = String,
}) {
  const [sectors, setSectors] = useState(
    /** @type {import('../../../../api/accounts/pieAllocation.js').SectorWeight[]} */ ([]),
  );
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
    load(getPieSectorAllocation(user.id, accountId, pieId), (a) => setSectors(a.sectors), {
      sectors: [],
    });
    load(getPieAssetAllocation(user.id, accountId, pieId), (a) => setAssets(a.items), {
      items: [],
    });
    load(getPieMarketCapAllocation(user.id, accountId, pieId), (a) => setCaps(a.items), {
      items: [],
    });
    return () => {
      current = false;
    };
  }, [user.id, accountId, pieId, refreshKey]);

  // eslint-disable-next-line react-hooks/exhaustive-deps -- `refreshKey` reloads the growth with the holdings
  const loadCagr = useMemo(
    () => () => getPieCagr(user.id, accountId, pieId),
    [user.id, accountId, pieId, refreshKey],
  );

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
        symbol={`pie-${pieId}`}
        load={loadCagr}
        note="Compound annual growth rate over each trailing window, price return excluding dividends, blending each holding by its current value."
      />
      <HoldingsHeatmap holdings={holdings} instruments={instruments} money={money} />
    </>
  );
}
