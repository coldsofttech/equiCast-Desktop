"""Investment accounts (ISA, GIA and so on), served under ``/api/v1/users/{user_id}/accounts``."""

from functools import lru_cache
from typing import TYPE_CHECKING, Annotated, Any

from equicast import AccountStore
from fastapi import APIRouter, Depends, HTTPException, status

from equicast_api.routers.v1.ids import AccountId, UserId
from equicast_api.routers.v1.users.accounts.holdings import Holdings
from equicast_api.routers.v1.users.accounts.holdings import _response as _holding_response
from equicast_api.routers.v1.users.accounts.pies import Pies
from equicast_api.routers.v1.users.accounts.valuation import Valued
from equicast_api.schemas.v1 import AccountCreate, AccountDetailResponse, AccountResponse
from equicast_api.schemas.v1.users.accounts.accounts import AccountPieResponse, PiePositionResponse

if TYPE_CHECKING:
    from equicast import Account, HoldingStore, PieStore, Valuer

router = APIRouter(prefix="/users/{user_id}/accounts", tags=["accounts"])

CREATE_ERRORS: dict[int | str, dict[str, Any]] = {
    status.HTTP_404_NOT_FOUND: {"description": "No such user."},
    status.HTTP_409_CONFLICT: {"description": "The user already has an account with this name."},
    status.HTTP_422_UNPROCESSABLE_CONTENT: {"description": "Invalid account details."},
}

ACCOUNT_ERRORS: dict[int | str, dict[str, Any]] = {
    status.HTTP_404_NOT_FOUND: {"description": "No such account."},
}
UPDATE_ERRORS: dict[int | str, dict[str, Any]] = {
    **ACCOUNT_ERRORS,
    status.HTTP_409_CONFLICT: {"description": "The user already has an account with this name."},
    status.HTTP_422_UNPROCESSABLE_CONTENT: {"description": "Invalid account details."},
}


@lru_cache
def get_account_store() -> AccountStore:
    """Return the account store, created once per process in the user's app data folder."""
    return AccountStore()


Accounts = Annotated[AccountStore, Depends(get_account_store)]


def _response(
    account: Account,
    user_id: int | None = None,
    holdings: HoldingStore | None = None,
    valuer: Valuer | None = None,
    pies: PieStore | None = None,
) -> AccountResponse:
    """Describe the account, with its holdings' (and pies') worth when the means to value them are given."""
    from equicast import total_of

    held = holdings.for_account(user_id, account.id) if holdings and valuer and user_id else []
    pie_list = pies.for_account(user_id, account.id) if pies and valuer and user_id else []
    pie_items = [item for pie in pie_list for item in pies.holdings(user_id, account.id, pie.id)]
    if valuer:
        valuer.warm([h.ticker for h in held] + [item.symbol for item in pie_items])
    values = (
        [valuer.value(holding) for holding in held]
        + [valuer.position(i.symbol, i.quantity, i.average_price) for i in pie_items]
        if valuer
        else []
    )
    total = total_of(values) if valuer else None
    return AccountResponse(
        id=account.id,
        name=account.name,
        description=account.description,
        account_type=account.account_type,
        vendor=account.vendor,
        icon=account.icon,
        **(
            {
                "value": total.value,
                "cost": total.cost,
                "profit": total.profit,
                "profit_pct": total.profit_pct,
                "holdings_count": len(held) + len(pie_items),
                "pies_count": len(pie_list),
                "unpriced_count": sum(v.price is None for v in values),
            }
            if total
            else {}
        ),
    )


@router.get("", summary="List accounts")
def list_accounts(
    user_id: UserId, accounts: Accounts, holdings: Holdings, pies: Pies, valuer: Valued
) -> list[AccountResponse]:
    """Return the user's accounts, oldest first, with what their holdings and pies are worth."""
    return [
        _response(account, user_id, holdings, valuer, pies)
        for account in accounts.for_user(user_id)
    ]


@router.post(
    "",
    summary="Create an account",
    status_code=status.HTTP_201_CREATED,
    responses=CREATE_ERRORS,
)
def create_account(user_id: UserId, body: AccountCreate, accounts: Accounts) -> AccountResponse:
    """Add an account. Refused if the user already has one with this name."""
    from equicast import AccountExistsError, UnknownUserError

    try:
        account = accounts.create(
            user_id, body.name, body.account_type, body.description, body.vendor, body.icon
        )
    except UnknownUserError as exc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except AccountExistsError as exc:
        raise HTTPException(status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(exc)) from exc
    return _response(account)


@router.get("/{account_id}", summary="Get an account", responses=ACCOUNT_ERRORS)
def get_account(
    user_id: UserId,
    account_id: AccountId,
    accounts: Accounts,
    holdings: Holdings,
    pies: Pies,
    valuer: Valued,
) -> AccountDetailResponse:
    """Return one account with its direct holdings and its pies (each with its holdings), valued.

    The account's totals cover the direct holdings and the pies together.
    """
    from equicast import NotFoundError, UnknownAccountError, total_of

    try:
        account = accounts.get(user_id, account_id)
        held = holdings.for_account(user_id, account_id)
        pie_list = pies.for_account(user_id, account_id)
        pie_holdings = {
            pie.id: pies.holdings(user_id, account_id, pie.id) for pie in pie_list
        }
    except (UnknownAccountError, NotFoundError) as exc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    valuer.warm(
        [h.ticker for h in held] + [p.symbol for items in pie_holdings.values() for p in items]
    )
    pie_responses: list[AccountPieResponse] = []
    values = [valuer.value(holding) for holding in held]
    for pie in pie_list:
        positions = [
            (item, valuer.position(item.symbol, item.quantity, item.average_price))
            for item in pie_holdings[pie.id]
        ]
        total = total_of(valued for _, valued in positions)
        values.extend(valued for _, valued in positions)
        pie_responses.append(
            AccountPieResponse(
                id=pie.id,
                name=pie.name,
                description=pie.description,
                icon=pie.icon,
                value=total.value,
                cost=total.cost,
                profit=total.profit,
                profit_pct=total.profit_pct,
                holdings=[
                    PiePositionResponse(
                        symbol=item.symbol,
                        quantity=item.quantity,
                        average_price=item.average_price,
                        price=valued.price,
                        value=valued.value,
                        profit=valued.profit,
                        profit_pct=valued.profit_pct,
                    )
                    for item, valued in positions
                ],
            )
        )
    total = total_of(values)
    base = _response(account)
    return AccountDetailResponse(
        **{
            **base.model_dump(),
            "value": total.value,
            "cost": total.cost,
            "profit": total.profit,
            "profit_pct": total.profit_pct,
            "holdings_count": len(held) + sum(len(p.holdings) for p in pie_responses),
            "pies_count": len(pie_responses),
            "unpriced_count": sum(v.price is None for v in values),
        },
        holdings=[_holding_response(holding, valuer) for holding in held],
        pies=pie_responses,
    )


@router.put("/{account_id}", summary="Change an account", responses=UPDATE_ERRORS)
def update_account(
    user_id: UserId, account_id: AccountId, body: AccountCreate, accounts: Accounts
) -> AccountResponse:
    """Replace an account's details. Refused if another account already has the name."""
    from equicast import AccountExistsError, UnknownAccountError

    try:
        account = accounts.update(
            user_id,
            account_id,
            body.name,
            body.account_type,
            body.description,
            body.vendor,
            body.icon,
        )
    except UnknownAccountError as exc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except AccountExistsError as exc:
        raise HTTPException(status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(exc)) from exc
    return _response(account)


@router.delete(
    "/{account_id}",
    summary="Delete an account",
    status_code=status.HTTP_204_NO_CONTENT,
    responses=ACCOUNT_ERRORS,
)
def delete_account(user_id: UserId, account_id: AccountId, accounts: Accounts) -> None:
    """Permanently remove an account."""
    from equicast import UnknownAccountError

    try:
        accounts.delete(user_id, account_id)
    except UnknownAccountError as exc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
