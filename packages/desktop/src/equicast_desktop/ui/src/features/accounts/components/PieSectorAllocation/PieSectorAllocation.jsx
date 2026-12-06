import { useEffect, useState } from 'react';
import { getPieSectorAllocation } from '../../../../api/accounts/index.js';
import { SectorAllocation } from '../../../../shared/components/SectorAllocation/SectorAllocation.jsx';

/**
 * The pie's value spread across sectors; shows nothing while loading or when none is known.
 * @param {object} props
 * @param {{id: number}} props.user
 * @param {number} props.accountId
 * @param {number} props.pieId
 * @param {unknown} [props.refreshKey] Reloads the allocation when it changes, e.g. the holdings.
 */
export function PieSectorAllocation({ user, accountId, pieId, refreshKey }) {
  const [sectors, setSectors] = useState(
    /** @type {import('../../../../api/accounts/pieAllocation.js').SectorWeight[]} */ ([]),
  );

  useEffect(() => {
    let current = true;
    getPieSectorAllocation(user.id, accountId, pieId)
      .then((allocation) => current && setSectors(allocation.sectors))
      .catch(() => current && setSectors([]));
    return () => {
      current = false;
    };
  }, [user.id, accountId, pieId, refreshKey]);

  return sectors.length === 0 ? null : <SectorAllocation sectors={sectors} />;
}
