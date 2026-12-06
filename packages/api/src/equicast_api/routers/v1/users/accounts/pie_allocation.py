"""A pie's value spread across sectors, served under
``/api/v1/users/{user_id}/accounts/{account_id}/pies/{pie_id}``."""

from typing import Any

from equicast import SectorWeight, Weight, by_sector
from fastapi import APIRouter, HTTPException, status

from equicast_api.routers.v1.ids import AccountId, PieId, UserId
from equicast_api.routers.v1.market.common import Market
from equicast_api.routers.v1.users.accounts.pies import Pies
from equicast_api.routers.v1.users.accounts.valuation import Valued
from equicast_api.schemas.v1 import SectorAllocationResponse, SectorWeightResponse, WeightResponse

router = APIRouter(
    prefix="/users/{user_id}/accounts/{account_id}/pies/{pie_id}", tags=["pies"]
)

ERRORS: dict[int | str, dict[str, Any]] = {
    status.HTTP_404_NOT_FOUND: {"description": "No such account or pie."},
}


def _weight(weight: Weight) -> WeightResponse:
    return WeightResponse(name=weight.name, value=weight.value, percent=weight.percent)


def _sector(sector: SectorWeight) -> SectorWeightResponse:
    return SectorWeightResponse(
        name=sector.name,
        value=sector.value,
        percent=sector.percent,
        industries=[_weight(industry) for industry in sector.industries],
    )


@router.get(
    "/sector-allocation", summary="Get a pie's sector allocation", responses=ERRORS
)
def get_pie_sector_allocation(
    user_id: UserId,
    account_id: AccountId,
    pie_id: PieId,
    pies: Pies,
    market: Market,
    valued: Valued,
) -> SectorAllocationResponse:
    """Return the pie's current value spread across sectors, and each sector's industries.

    A holding with no known price is left out, and one the market has no sector for counts under
    `Other`. If the vendor cannot be reached, every holding counts under `Other`.
    """
    from equicast import NotFoundError
    from equicast_market import MarketDataError

    try:
        holdings = pies.holdings(user_id, account_id, pie_id, valued.price)
    except NotFoundError as exc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    values = {h.symbol: h.value for h in holdings if h.value}
    try:
        classes = {
            s.symbol: (s.sector, s.industry) for s in market.snapshots(list(values))
        }
    except (MarketDataError, ValueError):
        classes = {}
    sectors = by_sector(values, classes)
    return SectorAllocationResponse(
        total=sum(s.value for s in sectors), sectors=[_sector(s) for s in sectors]
    )
