"""Holdings kept directly in an account, served under
``/api/v1/users/{user_id}/accounts/{account_id}/holdings``."""

from functools import lru_cache
from typing import TYPE_CHECKING, Annotated, Any

from equicast import HoldingStore
from fastapi import APIRouter, Depends, HTTPException, status

from equicast_api.routers.v1.ids import AccountId, UserId
from equicast_api.routers.v1.market.common import icon_url
from equicast_api.schemas.v1 import HoldingCreate, HoldingResponse

if TYPE_CHECKING:
    from equicast import Holding

router = APIRouter(prefix="/users/{user_id}/accounts/{account_id}/holdings", tags=["holdings"])

ACCOUNT_ERRORS: dict[int | str, dict[str, Any]] = {
    status.HTTP_404_NOT_FOUND: {"description": "No such account."},
}
CREATE_ERRORS: dict[int | str, dict[str, Any]] = {
    **ACCOUNT_ERRORS,
    status.HTTP_409_CONFLICT: {"description": "The account already holds this ticker."},
    status.HTTP_422_UNPROCESSABLE_CONTENT: {"description": "Invalid holding details."},
}


@lru_cache
def get_holding_store() -> HoldingStore:
    """Return the holding store, created once per process in the user's app data folder."""
    return HoldingStore()


Holdings = Annotated[HoldingStore, Depends(get_holding_store)]


def _response(holding: Holding) -> HoldingResponse:
    return HoldingResponse(
        id=holding.id,
        ticker=holding.ticker,
        name=holding.name,
        exchange=holding.exchange,
        instrument_type=holding.instrument_type,
        icon_url=icon_url(holding.website),
        quantity=holding.quantity,
        average_price=holding.average_price,
        currency=holding.currency,
    )


@router.get("", summary="List holdings", responses=ACCOUNT_ERRORS)
def list_holdings(
    user_id: UserId, account_id: AccountId, holdings: Holdings
) -> list[HoldingResponse]:
    """Return the account's holdings, oldest first."""
    from equicast import UnknownAccountError

    try:
        return [_response(holding) for holding in holdings.for_account(user_id, account_id)]
    except UnknownAccountError as exc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.post(
    "",
    summary="Add a holding",
    status_code=status.HTTP_201_CREATED,
    responses=CREATE_ERRORS,
)
def create_holding(
    user_id: UserId, account_id: AccountId, body: HoldingCreate, holdings: Holdings
) -> HoldingResponse:
    """Add a holding straight to the account. Refused if the account already holds the ticker."""
    from equicast import HoldingExistsError, UnknownAccountError

    try:
        holding = holdings.add(
            user_id,
            account_id,
            body.ticker,
            body.name,
            body.exchange,
            body.instrument_type,
            body.website,
            body.quantity,
            body.average_price,
        )
    except UnknownAccountError as exc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except HoldingExistsError as exc:
        raise HTTPException(status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(exc)) from exc
    return _response(holding)
