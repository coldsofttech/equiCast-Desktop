"""An account's value spread across sectors and more, and its growth, served under
``/api/v1/users/{user_id}/accounts/{account_id}``.

Every holding counts: those kept straight in the account and those in its pies, a symbol held in
both adding up."""

from typing import TYPE_CHECKING, Any

from equicast import by_group, by_sector
from fastapi import APIRouter, HTTPException, status

from equicast_api.routers.v1.ids import AccountId, UserId
from equicast_api.routers.v1.market.common import Market
from equicast_api.routers.v1.users.accounts.holdings import Holdings
from equicast_api.routers.v1.users.accounts.pie_allocation import (
    _quote_type,
    _response,
    _sector,
    _usd,
)
from equicast_api.routers.v1.users.accounts.pies import Pies
from equicast_api.routers.v1.users.accounts.valuation import Valued
from equicast_api.schemas.v1 import AllocationResponse, CagrResponse, SectorAllocationResponse

if TYPE_CHECKING:
    from equicast import HoldingStore, PieStore, Valuer

router = APIRouter(prefix="/users/{user_id}/accounts/{account_id}", tags=["accounts"])

ERRORS: dict[int | str, dict[str, Any]] = {
    status.HTTP_404_NOT_FOUND: {"description": "No such account."},
}


def account_values(
    user_id: int,
    account_id: int,
    holdings: "HoldingStore",
    pies: "PieStore",
    valued: "Valuer",
) -> dict[str, float]:
    """Return what each priced holding of the account is worth, in the user's currency."""
    from equicast import NotFoundError, UnknownAccountError

    try:
        direct = holdings.for_account(user_id, account_id)
        in_pies = [
            item
            for pie in pies.for_account(user_id, account_id)
            for item in pies.holdings(user_id, account_id, pie.id, valued.price)
        ]
    except (UnknownAccountError, NotFoundError) as exc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    valued.warm([h.ticker for h in direct] + [p.symbol for p in in_pies])
    values: dict[str, float] = {}
    positions = [(h.ticker, valued.value(h).value) for h in direct] + [
        (p.symbol, p.value) for p in in_pies
    ]
    for symbol, value in positions:
        if value:
            values[symbol.upper()] = values.get(symbol.upper(), 0.0) + value
    return values


@router.get(
    "/sector-allocation", summary="Get an account's sector allocation", responses=ERRORS
)
def get_account_sector_allocation(
    user_id: UserId,
    account_id: AccountId,
    holdings: Holdings,
    pies: Pies,
    market: Market,
    valued: Valued,
) -> SectorAllocationResponse:
    """Return the account's current value spread across sectors, and each sector's industries.

    A holding with no known price is left out, and one the market has no sector for counts under
    `Other`. If the vendor cannot be reached, every holding counts under `Other`.
    """
    from equicast_market import MarketDataError

    values = account_values(user_id, account_id, holdings, pies, valued)
    try:
        classes = {
            s.symbol.upper(): (s.sector, s.industry) for s in market.snapshots(list(values))
        }
    except (MarketDataError, ValueError):
        classes = {}
    sectors = by_sector(values, classes)
    return SectorAllocationResponse(
        total=sum(s.value for s in sectors), sectors=[_sector(s) for s in sectors]
    )


@router.get(
    "/asset-allocation", summary="Get an account's asset allocation", responses=ERRORS
)
def get_account_asset_allocation(
    user_id: UserId,
    account_id: AccountId,
    holdings: Holdings,
    pies: Pies,
    market: Market,
    valued: Valued,
) -> AllocationResponse:
    """Return the account's current value spread across asset classes (stocks, ETFs and so on).

    A holding the market has no type for counts under `Unknown`.
    """
    from equicast import asset_class

    values = account_values(user_id, account_id, holdings, pies, valued)
    groups = {symbol: asset_class(_quote_type(market, symbol)) for symbol in values}
    return _response(by_group(values, groups))


@router.get(
    "/market-cap-allocation", summary="Get an account's market cap allocation", responses=ERRORS
)
def get_account_market_cap_allocation(
    user_id: UserId,
    account_id: AccountId,
    holdings: Holdings,
    pies: Pies,
    market: Market,
    valued: Valued,
) -> AllocationResponse:
    """Return the account's current value spread across market cap bands, largest company first.

    A fund counts by its net assets. A holding with no known market cap counts under `Unknown`.
    """
    from equicast import cap_band, cap_bands
    from equicast_market import MarketDataError

    values = account_values(user_id, account_id, holdings, pies, valued)
    try:
        snapshots = market.snapshots(list(values))
    except (MarketDataError, ValueError):
        snapshots = []
    rates: dict[str, float | None] = {}
    groups: dict[str, str] = {}
    for snapshot in snapshots:
        usd = _usd(market, snapshot.currency or valued.currency, rates)
        cap = snapshot.market_cap
        groups[snapshot.symbol.upper()] = cap_band(
            cap * usd if cap is not None and usd else None
        )
    return _response(by_group(values, groups, cap_bands()))


@router.get("/cagr", summary="Get an account's growth", responses=ERRORS)
def get_account_cagr(
    user_id: UserId,
    account_id: AccountId,
    holdings: Holdings,
    pies: Pies,
    market: Market,
    valued: Valued,
) -> CagrResponse:
    """Return the compound annual growth rate over the last 1, 2, 3, 5 and 10 years.

    Each holding's own price growth is blended by what it is worth now, so it shows how the
    holdings performed, not when they were bought. A period is `null` unless holdings making up
    at least half of the account's value have that much history.
    """
    from equicast import weighted_rates
    from equicast_market import MarketDataError

    values = account_values(user_id, account_id, holdings, pies, valued)
    rates: dict[str, dict[int, float | None]] = {}
    for symbol in values:
        try:
            rates[symbol] = market.cagr(symbol)
        except (MarketDataError, ValueError):
            continue
    blended = weighted_rates(values, rates)
    return CagrResponse(cagr={str(years): rate for years, rate in blended.items()})
