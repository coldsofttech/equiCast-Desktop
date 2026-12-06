"""Trades of a holding, served under
``/api/v1/users/{user_id}/accounts/{account_id}/holdings/{ticker}/transactions``."""

from functools import lru_cache
from typing import TYPE_CHECKING, Annotated, Any, Literal

from equicast import TransactionStore
from fastapi import APIRouter, Depends, HTTPException, Query, status

from equicast_api.routers.v1.ids import AccountId, UserId
from equicast_api.schemas.v1.users.accounts.transactions import (
    TransactionOriginalResponse,
    TransactionCreated,
    TransactionPageResponse,
    TransactionResponse,
    TransactionWrite,
)

if TYPE_CHECKING:
    from equicast import Transaction

router = APIRouter(
    prefix="/users/{user_id}/accounts/{account_id}/holdings/{ticker}/transactions",
    tags=["transactions"],
)

ERRORS: dict[int | str, dict[str, Any]] = {
    status.HTTP_404_NOT_FOUND: {"description": "No such account or transaction."},
    status.HTTP_422_UNPROCESSABLE_CONTENT: {"description": "Invalid transaction details."},
}

SortKey = Literal[
    "date", "side", "quantity", "price", "fx_rate", "cost_price", "total_value", "balance"
]


@lru_cache
def get_transaction_store() -> TransactionStore:
    """Return the transaction store, created once per process in the user's app data folder."""
    return TransactionStore()


Transactions = Annotated[TransactionStore, Depends(get_transaction_store)]


def _response(item: "Transaction") -> TransactionResponse:
    return TransactionResponse(
        id=item.id,
        ticker=item.ticker,
        trade_date=item.trade_date,
        side=item.side,
        quantity=item.quantity,
        price=item.price,
        currency=item.currency,
        fx_rate=item.fx_rate,
        cost_price=item.cost_price,
        total_value=item.quantity * item.cost_price,
        pie_id=item.pie_id,
        pie_name=item.pie_name,
        opening=item.opening,
        balance=item.balance,
        realised=item.realised,
        edited_at=item.edited_at,
        original=TransactionOriginalResponse(**vars(item.original)) if item.original else None,
    )


def _fail(exc: Exception) -> HTTPException:
    from equicast import NotFoundError

    code = (
        status.HTTP_404_NOT_FOUND
        if isinstance(exc, NotFoundError)
        else status.HTTP_422_UNPROCESSABLE_CONTENT
    )
    return HTTPException(code, detail=str(exc))


@router.get("", summary="List a holding's transactions", responses=ERRORS)
def list_transactions(
    user_id: UserId,
    account_id: AccountId,
    ticker: str,
    transactions: Transactions,
    page: Annotated[int, Query(ge=1)] = 1,
    size: Annotated[int, Query(ge=1, le=100)] = 5,
    side: Annotated[Literal["BUY", "SELL"] | None, Query(description="Only this side.")] = None,
    sort: Annotated[SortKey, Query(description="The column to order by.")] = "date",
    ascending: Annotated[bool, Query(description="Oldest or smallest first.")] = False,
) -> TransactionPageResponse:
    """List the holding's trades, newest first by default, in the account and its pies."""
    from equicast import NotFoundError

    try:
        found = transactions.for_holding(
            user_id, account_id, ticker, page, size, side, sort, ascending
        )
    except NotFoundError as exc:
        raise _fail(exc) from exc
    return TransactionPageResponse(total=found.total, items=[_response(i) for i in found.items])


@router.post(
    "", summary="Add a transaction", status_code=status.HTTP_201_CREATED, responses=ERRORS
)
def add_transaction(
    user_id: UserId,
    account_id: AccountId,
    ticker: str,
    body: TransactionWrite,
    transactions: Transactions,
) -> TransactionCreated:
    """Record a buy or sell and bring the holding's quantity and average price up to date."""
    from equicast import NotFoundError, ValidationError

    try:
        new_id = transactions.add(
            user_id, account_id, ticker, body.trade_date, body.side, body.quantity, body.price,
            body.fx_rate, body.pie_id,
        )
    except (NotFoundError, ValidationError) as exc:
        raise _fail(exc) from exc
    return TransactionCreated(id=new_id)


@router.put("/{transaction_id}", summary="Change a transaction", responses=ERRORS)
def change_transaction(
    user_id: UserId,
    account_id: AccountId,
    ticker: str,
    transaction_id: int,
    body: TransactionWrite,
    transactions: Transactions,
) -> None:
    """Change a trade; its earlier values are kept for audit."""
    from equicast import NotFoundError, ValidationError

    try:
        transactions.update(
            user_id, account_id, ticker, transaction_id, body.trade_date, body.side,
            body.quantity, body.price, body.fx_rate,
        )
    except (NotFoundError, ValidationError) as exc:
        raise _fail(exc) from exc


@router.delete(
    "/{transaction_id}",
    summary="Delete a transaction",
    status_code=status.HTTP_204_NO_CONTENT,
    responses=ERRORS,
)
def delete_transaction(
    user_id: UserId,
    account_id: AccountId,
    ticker: str,
    transaction_id: int,
    transactions: Transactions,
) -> None:
    """Delete a trade; it is kept for audit but no longer counts."""
    from equicast import NotFoundError, ValidationError

    try:
        transactions.delete(user_id, account_id, ticker, transaction_id)
    except (NotFoundError, ValidationError) as exc:
        raise _fail(exc) from exc
