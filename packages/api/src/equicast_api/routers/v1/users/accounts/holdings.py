"""Holdings kept directly in an account, served under
``/api/v1/users/{user_id}/accounts/{account_id}/holdings``."""

from functools import lru_cache
from typing import TYPE_CHECKING, Annotated, Any

from equicast import HoldingStore
from fastapi import APIRouter, Depends, HTTPException, status

from equicast_api.routers.v1.ids import AccountId, UserId
from equicast_api.routers.v1.market.common import icon_url
from equicast_api.routers.v1.users.accounts.valuation import Valued
from equicast_api.schemas.v1 import HoldingCreate, HoldingResponse

if TYPE_CHECKING:
    from equicast import Holding, Valuer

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


def _response(holding: Holding, valuer: Valuer) -> HoldingResponse:
    valued = valuer.value(holding)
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
        price=valued.price,
        value=valued.value,
        profit=valued.profit,
        profit_pct=valued.profit_pct,
    )


@router.get("", summary="List holdings", responses=ACCOUNT_ERRORS)
def list_holdings(
    user_id: UserId, account_id: AccountId, holdings: Holdings, valuer: Valued
) -> list[HoldingResponse]:
    """Return the account's holdings with their latest value and profit, oldest first."""
    from equicast import UnknownAccountError

    try:
        held = holdings.for_account(user_id, account_id)
        valuer.warm(holding.ticker for holding in held)
        return [_response(holding, valuer) for holding in held]
    except UnknownAccountError as exc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.post(
    "",
    summary="Add a holding",
    status_code=status.HTTP_201_CREATED,
    responses=CREATE_ERRORS,
)
def create_holding(
    user_id: UserId,
    account_id: AccountId,
    body: HoldingCreate,
    holdings: Holdings,
    valuer: Valued,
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
    return _response(holding, valuer)
