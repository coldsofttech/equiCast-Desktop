"""Trades of every holding in an account or a pie, served under
``/api/v1/users/{user_id}/accounts/{account_id}/transactions`` and
``/api/v1/users/{user_id}/accounts/{account_id}/pies/{pie_id}/transactions``."""

from typing import Annotated, Literal

from fastapi import APIRouter, Query

from equicast_api.routers.v1.ids import AccountId, PieId, UserId
from equicast_api.routers.v1.users.accounts.transactions import (
    ERRORS,
    SortKey,
    Transactions,
    _fail,
    _response,
)
from equicast_api.schemas.v1.users.accounts.transactions import TransactionPageResponse

router = APIRouter(prefix="/users/{user_id}/accounts/{account_id}", tags=["transactions"])

Page = Annotated[int, Query(ge=1)]
Size = Annotated[int, Query(ge=1, le=100)]
Side = Annotated[Literal["BUY", "SELL"] | None, Query(description="Only this side.")]
Sort = Annotated[SortKey, Query(description="The column to order by.")]
Ascending = Annotated[bool, Query(description="Oldest or smallest first.")]


def _page(
    transactions: Transactions,
    user_id: int,
    account_id: int,
    pie_id: int | None,
    page: int,
    size: int,
    side: str | None,
    sort: str,
    ascending: bool,
) -> TransactionPageResponse:
    from equicast import NotFoundError

    try:
        found = transactions.for_scope(
            user_id, account_id, pie_id, page, size, side, sort, ascending
        )
    except NotFoundError as exc:
        raise _fail(exc) from exc
    return TransactionPageResponse(total=found.total, items=[_response(i) for i in found.items])


@router.get("/transactions", summary="List an account's transactions", responses=ERRORS)
def list_account_transactions(
    user_id: UserId,
    account_id: AccountId,
    transactions: Transactions,
    page: Page = 1,
    size: Size = 5,
    side: Side = None,
    sort: Sort = "date",
    ascending: Ascending = False,
) -> TransactionPageResponse:
    """List the trades of every holding in the account and its pies, newest first by default."""
    return _page(transactions, user_id, account_id, None, page, size, side, sort, ascending)


@router.get(
    "/pies/{pie_id}/transactions", summary="List a pie's transactions", responses=ERRORS
)
def list_pie_transactions(
    user_id: UserId,
    account_id: AccountId,
    pie_id: PieId,
    transactions: Transactions,
    page: Page = 1,
    size: Size = 5,
    side: Side = None,
    sort: Sort = "date",
    ascending: Ascending = False,
) -> TransactionPageResponse:
    """List the trades of every holding in the pie, newest first by default."""
    return _page(transactions, user_id, account_id, pie_id, page, size, side, sort, ascending)
