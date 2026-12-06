"""Pies kept in an account, served under
``/api/v1/users/{user_id}/accounts/{account_id}/pies``."""

from functools import lru_cache
from typing import TYPE_CHECKING, Annotated, Any

from equicast import PieStore
from fastapi import APIRouter, Depends, HTTPException, status

from equicast_api.routers.v1.ids import AccountId, PieId, UserId
from equicast_api.routers.v1.users.accounts.valuation import Valued
from equicast_api.schemas.v1 import (
    PieAllocationsReplace,
    PieCreate,
    PieHoldingResponse,
    PieMove,
    PieResponse,
    PieUpdate,
)

if TYPE_CHECKING:
    from equicast import Pie, PieHolding, Valuer

router = APIRouter(prefix="/users/{user_id}/accounts/{account_id}/pies", tags=["pies"])

ACCOUNT_ERRORS: dict[int | str, dict[str, Any]] = {
    status.HTTP_404_NOT_FOUND: {"description": "No such account."},
}
CREATE_ERRORS: dict[int | str, dict[str, Any]] = {
    **ACCOUNT_ERRORS,
    status.HTTP_409_CONFLICT: {"description": "The account already has a pie with this name."},
    status.HTTP_422_UNPROCESSABLE_CONTENT: {"description": "Invalid pie details."},
}


@lru_cache
def get_pie_store() -> PieStore:
    """Return the pie store, created once per process in the user's app data folder."""
    return PieStore()


Pies = Annotated[PieStore, Depends(get_pie_store)]

PIE_ERRORS: dict[int | str, dict[str, Any]] = {
    status.HTTP_404_NOT_FOUND: {"description": "No such account or pie."},
}
REPLACE_ERRORS: dict[int | str, dict[str, Any]] = {
    **PIE_ERRORS,
    status.HTTP_409_CONFLICT: {
        "description": "A holding left out still has a quantity; export it first."
    },
    status.HTTP_422_UNPROCESSABLE_CONTENT: {
        "description": "Invalid allocations: duplicates, out of range, or not totalling 100%."
    },
}


def _response(pie: Pie) -> PieResponse:
    return PieResponse(id=pie.id, name=pie.name, description=pie.description, icon=pie.icon)


def _holding_response(holding: PieHolding, valuer: Valuer) -> PieHoldingResponse:
    base = valuer.base_of(holding.symbol, holding.average_price) if holding.quantity else None
    return PieHoldingResponse(
        symbol=holding.symbol,
        target_pct=holding.target_pct,
        quantity=holding.quantity,
        average_price=holding.average_price,
        price=holding.price,
        value=holding.value,
        actual_pct=holding.actual_pct,
        drift_pct=holding.drift_pct,
        base_currency=base.currency if base else "",
        base_price=base.price if base else None,
        base_average_price=base.average_price if base else None,
        base_cost=holding.quantity * base.average_price if base else None,
        base_approximate=base.approximate if base else False,
    )


@router.get("", summary="List pies", responses=ACCOUNT_ERRORS)
def list_pies(user_id: UserId, account_id: AccountId, pies: Pies) -> list[PieResponse]:
    """Return the account's pies, oldest first."""
    from equicast import UnknownAccountError

    try:
        return [_response(pie) for pie in pies.for_account(user_id, account_id)]
    except UnknownAccountError as exc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.post("", summary="Add a pie", status_code=status.HTTP_201_CREATED, responses=CREATE_ERRORS)
def create_pie(user_id: UserId, account_id: AccountId, body: PieCreate, pies: Pies) -> PieResponse:
    """Add a pie to the account. Refused if the account already has a pie with this name."""
    from equicast import PieExistsError, UnknownAccountError

    try:
        pie = pies.add(user_id, account_id, body.name, body.description, body.icon)
    except UnknownAccountError as exc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except PieExistsError as exc:
        raise HTTPException(status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(exc)) from exc
    return _response(pie)


@router.patch(
    "/{pie_id}",
    summary="Edit a pie",
    responses={
        **PIE_ERRORS,
        status.HTTP_409_CONFLICT: {"description": "The account already has a pie with this name."},
        status.HTTP_422_UNPROCESSABLE_CONTENT: {"description": "Invalid pie details."},
    },
)
def update_pie(
    user_id: UserId, account_id: AccountId, pie_id: PieId, body: PieUpdate, pies: Pies
) -> PieResponse:
    """Change a pie's name, description or icon; fields left out stay as they are."""
    from equicast import NotFoundError, PieExistsError

    changed = body.model_fields_set
    try:
        pie = pies.get(user_id, account_id, pie_id)
        name = body.name if "name" in changed and body.name is not None else pie.name
        description = (
            body.description
            if "description" in changed and body.description is not None
            else pie.description
        )
        icon = body.icon if "icon" in changed else pie.icon
        pie = pies.update(user_id, account_id, pie_id, name, description, icon)
    except NotFoundError as exc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except PieExistsError as exc:
        raise HTTPException(status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(exc)) from exc
    return _response(pie)


@router.delete(
    "/{pie_id}",
    summary="Delete a pie",
    status_code=status.HTTP_204_NO_CONTENT,
    responses={
        **PIE_ERRORS,
        status.HTTP_409_CONFLICT: {
            "description": "A holding in the pie still has a quantity; export it first."
        },
    },
)
def delete_pie(user_id: UserId, account_id: AccountId, pie_id: PieId, pies: Pies) -> None:
    """Delete a pie and its allocations. Refused while any of its holdings has a quantity."""
    from equicast import NotFoundError, PieNotEmptyError

    try:
        pies.delete(user_id, account_id, pie_id)
    except NotFoundError as exc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except PieNotEmptyError as exc:
        raise HTTPException(status.HTTP_409_CONFLICT, detail=str(exc)) from exc


MOVE_ERRORS: dict[int | str, dict[str, Any]] = {
    status.HTTP_404_NOT_FOUND: {"description": "No such account, pie or holding."},
    status.HTTP_422_UNPROCESSABLE_CONTENT: {
        "description": "Invalid percentage, or no quantity to move."
    },
}


@router.post(
    "/{pie_id}/import",
    summary="Move an account holding into a pie",
    responses=MOVE_ERRORS,
)
def import_into_pie(
    user_id: UserId,
    account_id: AccountId,
    pie_id: PieId,
    body: PieMove,
    pies: Pies,
    valued: Valued,
) -> list[PieHoldingResponse]:
    """Move a percentage of an account holding's quantity, and its cost, into the pie.

    The account no longer holds what moved. Targets never change; a symbol new to the pie starts
    at a 0% target.
    """
    from equicast import NotFoundError

    try:
        holdings = pies.import_holding(
            user_id, account_id, pie_id, body.symbol, body.percent, valued.price
        )
    except NotFoundError as exc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(exc)) from exc
    return [_holding_response(holding, valued) for holding in holdings]


@router.post(
    "/{pie_id}/export",
    summary="Move a pie holding into the account",
    responses=MOVE_ERRORS,
)
def export_from_pie(
    user_id: UserId,
    account_id: AccountId,
    pie_id: PieId,
    body: PieMove,
    pies: Pies,
    valued: Valued,
) -> list[PieHoldingResponse]:
    """Move a percentage of a pie holding's quantity, and its cost, into the account.

    The pie keeps the row and its target, even when its quantity reaches zero.
    """
    from equicast import NotFoundError

    try:
        holdings = pies.export_holding(
            user_id, account_id, pie_id, body.symbol, body.percent, valued.price
        )
    except NotFoundError as exc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(exc)) from exc
    return [_holding_response(holding, valued) for holding in holdings]


@router.get("/{pie_id}/holdings", summary="List a pie's holdings", responses=PIE_ERRORS)
def list_pie_holdings(
    user_id: UserId, account_id: AccountId, pie_id: PieId, pies: Pies, valued: Valued
) -> list[PieHoldingResponse]:
    """Return the pie's holdings with target, actual weight and drift, oldest first.

    Actual weight is each holding's value (quantity x latest price) over the pie's total value.
    A holding with a quantity but no known price has null value, weight and drift.
    """
    from equicast import NotFoundError

    try:
        holdings = pies.holdings(user_id, account_id, pie_id, valued.price)
    except NotFoundError as exc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    return [_holding_response(holding, valued) for holding in holdings]


@router.put("/{pie_id}/holdings", summary="Replace a pie's allocations", responses=REPLACE_ERRORS)
def replace_pie_holdings(
    user_id: UserId,
    account_id: AccountId,
    pie_id: PieId,
    body: PieAllocationsReplace,
    pies: Pies,
    valued: Valued,
) -> list[PieHoldingResponse]:
    """Store the pie's whole allocation set at once, or nothing at all.

    A non-empty set must total exactly 100%, with no repeated symbol and each allocation above 0
    and at most 100, to 2 decimals. Symbols already in the pie keep their quantity; new ones
    start at zero. Leaving out a symbol that still has a quantity is refused.
    """
    from equicast import NotFoundError, PieHoldingInUseError

    try:
        holdings = pies.replace_holdings(
            user_id,
            account_id,
            pie_id,
            [(item.symbol, item.target_pct) for item in body.allocations],
            valued.price,
        )
    except NotFoundError as exc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except PieHoldingInUseError as exc:
        raise HTTPException(status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(exc)) from exc
    return [_holding_response(holding, valued) for holding in holdings]
