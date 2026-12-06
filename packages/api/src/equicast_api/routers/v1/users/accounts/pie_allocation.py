"""A pie's value spread across sectors, and its growth, served under
``/api/v1/users/{user_id}/accounts/{account_id}/pies/{pie_id}``."""

from typing import TYPE_CHECKING, Any

from equicast import SectorWeight, Weight, by_group, by_sector
from fastapi import APIRouter, HTTPException, status

from equicast_api.routers.v1.ids import AccountId, PieId, UserId
from equicast_api.routers.v1.market.common import Market
from equicast_api.routers.v1.users.accounts.pies import Pies
from equicast_api.routers.v1.users.accounts.valuation import Valued
from equicast_api.schemas.v1 import (
    AllocationResponse,
    CagrResponse,
    SectorAllocationResponse,
    SectorWeightResponse,
    WeightResponse,
)

if TYPE_CHECKING:
    from equicast import MarketSearch, PieStore, Valuer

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


def _values(
    user_id: int, account_id: int, pie_id: int, pies: "PieStore", valued: "Valuer"
) -> dict[str, float]:
    """Return what each priced holding of the pie is worth, in the user's currency."""
    from equicast import NotFoundError

    try:
        holdings = pies.holdings(user_id, account_id, pie_id, valued.price)
    except NotFoundError as exc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    return {h.symbol: h.value for h in holdings if h.value}


def _response(weights: list[Weight]) -> AllocationResponse:
    return AllocationResponse(total=sum(w.value for w in weights), items=[_weight(w) for w in weights])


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
    from equicast_market import MarketDataError

    values = _values(user_id, account_id, pie_id, pies, valued)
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


@router.get("/asset-allocation", summary="Get a pie's asset allocation", responses=ERRORS)
def get_pie_asset_allocation(
    user_id: UserId,
    account_id: AccountId,
    pie_id: PieId,
    pies: Pies,
    market: Market,
    valued: Valued,
) -> AllocationResponse:
    """Return the pie's current value spread across asset classes (stocks, ETFs, funds and so on).

    A holding the market has no type for counts under `Unknown`.
    """
    from equicast import asset_class

    values = _values(user_id, account_id, pie_id, pies, valued)
    groups = {symbol: asset_class(_quote_type(market, symbol)) for symbol in values}
    return _response(by_group(values, groups))


@router.get("/market-cap-allocation", summary="Get a pie's market cap allocation", responses=ERRORS)
def get_pie_market_cap_allocation(
    user_id: UserId,
    account_id: AccountId,
    pie_id: PieId,
    pies: Pies,
    market: Market,
    valued: Valued,
) -> AllocationResponse:
    """Return the pie's current value spread across market cap bands, largest company first.

    A fund counts by its net assets. A holding with no known market cap counts under `Unknown`.
    """
    from equicast import cap_band, cap_bands
    from equicast_market import MarketDataError

    values = _values(user_id, account_id, pie_id, pies, valued)
    try:
        snapshots = market.snapshots(list(values))
    except (MarketDataError, ValueError):
        snapshots = []
    rates: dict[str, float | None] = {}
    groups: dict[str, str] = {}
    for snapshot in snapshots:
        usd = _usd(market, snapshot.currency or valued.currency, rates)
        cap = snapshot.market_cap
        groups[snapshot.symbol] = cap_band(cap * usd if cap is not None and usd else None)
    return _response(by_group(values, groups, cap_bands()))


@router.get("/cagr", summary="Get a pie's growth", responses=ERRORS)
def get_pie_cagr(
    user_id: UserId,
    account_id: AccountId,
    pie_id: PieId,
    pies: Pies,
    market: Market,
    valued: Valued,
) -> CagrResponse:
    """Return the compound annual growth rate over the last 1, 2, 3, 5 and 10 years.

    Each holding's own price growth is blended by what it is worth now, so it shows how the
    holdings performed, not when they were bought. A period is `null` unless holdings making up
    at least half of the pie's value have that much history.
    """
    from equicast import weighted_rates
    from equicast_market import MarketDataError

    values = _values(user_id, account_id, pie_id, pies, valued)
    rates: dict[str, dict[int, float | None]] = {}
    for symbol in values:
        try:
            rates[symbol] = market.cagr(symbol)
        except (MarketDataError, ValueError):
            continue
    blended = weighted_rates(values, rates)
    return CagrResponse(cagr={str(years): rate for years, rate in blended.items()})


def _quote_type(market: "MarketSearch", symbol: str) -> str:
    from equicast_market import MarketDataError

    try:
        details = market.details(symbol)
    except (MarketDataError, ValueError):
        return ""
    return details.quote_type if details else ""


def _usd(market: "MarketSearch", currency: str, rates: dict[str, float | None]) -> float | None:
    """Return how many US dollars one main unit of the currency buys, or ``None`` if unknown."""
    from equicast.imports import split_currency
    from equicast_market import MarketDataError

    major = split_currency(currency)[0]
    if major == "USD":
        return 1.0
    if major not in rates:
        try:
            quote = market.quote(f"{major}USD=X")
        except (MarketDataError, ValueError):
            quote = None
        rates[major] = quote.price if quote else None
    return rates[major]
