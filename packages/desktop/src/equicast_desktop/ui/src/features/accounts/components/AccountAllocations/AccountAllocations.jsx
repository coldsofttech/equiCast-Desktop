import { useMemo } from 'react';
import {
  getAccountAssetAllocation,
  getAccountCagr,
  getAccountMarketCapAllocation,
  getAccountSectorAllocation,
} from '../../../../api/accounts/index.js';
import { AllocationCards } from '../AllocationCards/AllocationCards.jsx';

/**
 * How the account's value is spread, its direct holdings and pies together: by sector, then asset
 * class beside market cap, then its growth and a heatmap of its holdings.
 * @param {object} props
 * @param {{id: number}} props.user
 * @param {number} props.accountId
 * @param {unknown} [props.refreshKey] Reloads the allocations when it changes, e.g. the holdings.
 * @param {import('../../../../shared/components/HoldingsHeatmap/buildTiles.js').HeatmapHolding[]} [props.holdings]
 * @param {Record<string, {name: string, icon_url: string}>} [props.instruments]
 * @param {(amount: number) => string} [props.money]
 */
export function AccountAllocations({ user, accountId, refreshKey, ...rest }) {
  const loaders = useMemo(
    () => ({
      sectors: () => getAccountSectorAllocation(user.id, accountId),
      assets: () => getAccountAssetAllocation(user.id, accountId),
      caps: () => getAccountMarketCapAllocation(user.id, accountId),
      cagr: () => getAccountCagr(user.id, accountId),
    }),
    // eslint-disable-next-line react-hooks/exhaustive-deps -- `refreshKey` reloads them with the holdings
    [user.id, accountId, refreshKey],
  );
  return (
    <AllocationCards scope={`account-${accountId}`} subject="account" loaders={loaders} {...rest} />
  );
}
