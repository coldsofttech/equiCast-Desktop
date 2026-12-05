"""Importing positions from a file into an account, served under
``/api/v1/users/{user_id}/accounts/{account_id}/imports`` (preview) and
``/api/v1/users/{user_id}/imports/{import_id}/commit``."""

from functools import lru_cache
from typing import TYPE_CHECKING, Annotated, Any

from equicast import ImportStore
from fastapi import APIRouter, Depends, HTTPException, Path, status

from equicast_api.routers.v1.ids import AccountId, UserId
from equicast_api.routers.v1.market.common import Market
from equicast_api.schemas.v1 import (
    ImportCommit,
    ImportCommitResponse,
    ImportInvalidRowResponse,
    ImportPositionResponse,
    ImportPreviewRequest,
    ImportPreviewResponse,
    ImportTradeResponse,
)

if TYPE_CHECKING:
    from equicast.imports import InvalidRow, PlannedPosition, TradeRow

router = APIRouter(prefix="/users/{user_id}", tags=["imports"])

PREVIEW_ERRORS: dict[int | str, dict[str, Any]] = {
    status.HTTP_404_NOT_FOUND: {"description": "No such account."},
    status.HTTP_409_CONFLICT: {"description": "The file was already imported into the account."},
    status.HTTP_422_UNPROCESSABLE_CONTENT: {"description": "Unknown source or unreadable file."},
}
COMMIT_ERRORS: dict[int | str, dict[str, Any]] = {
    status.HTTP_404_NOT_FOUND: {"description": "No such import, or it has expired."},
    status.HTTP_409_CONFLICT: {"description": "The file was already imported into the account."},
    status.HTTP_422_UNPROCESSABLE_CONTENT: {"description": "A chosen ticker is not in the file."},
}

ImportId = Annotated[str, Path(max_length=64, description="The id of a previewed import.")]


@lru_cache
def get_import_store() -> ImportStore:
    """Return the import store, created once per process so previews outlive a request."""
    return ImportStore()


Imports = Annotated[ImportStore, Depends(get_import_store)]


def _position(position: PlannedPosition) -> ImportPositionResponse:
    return ImportPositionResponse(
        ticker=position.ticker,
        add_quantity=position.add_quantity,
        add_average_price=position.add_average_price,
        quantity=position.quantity,
        average_price=position.average_price,
        existing=position.existing,
    )


def _trade(row: TradeRow) -> ImportTradeResponse:
    return ImportTradeResponse(
        row_number=row.row_number,
        trade_date=row.trade_date,
        ticker=row.ticker,
        side=row.side,
        no_of_shares=row.no_of_shares,
        price=row.price,
        currency=row.currency,
        fx_rate=row.fx_rate,
        sdrt=row.sdrt,
        fx_fee=row.fx_fee,
    )


def _invalid(row: InvalidRow) -> ImportInvalidRowResponse:
    return ImportInvalidRowResponse(row_number=row.row_number, ticker=row.ticker, reason=row.reason)


@router.post(
    "/accounts/{account_id}/imports",
    summary="Preview an import",
    responses=PREVIEW_ERRORS,
)
def preview_import(
    user_id: UserId, account_id: AccountId, body: ImportPreviewRequest, imports: Imports
) -> ImportPreviewResponse:
    """Read a file and return what it would write. Nothing is saved until commit.

    A trades file is replayed by date: the positions are what the trades leave, `duplicates` are
    trades already imported, and a sell larger than the quantity held on its date is listed in
    `invalid_rows`.
    """
    from equicast import DuplicateImportError, UnknownAccountError

    try:
        preview = imports.preview(user_id, account_id, body.source, body.content.encode())
    except UnknownAccountError as exc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except DuplicateImportError as exc:
        raise HTTPException(status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(exc)) from exc
    return ImportPreviewResponse(
        import_id=preview.import_id,
        source=preview.source,
        kind=preview.kind,
        positions=[_position(position) for position in preview.positions],
        trades=[_trade(row) for row in preview.trades],
        duplicates=[_trade(row) for row in preview.duplicates],
        invalid_rows=[_invalid(row) for row in preview.invalid_rows],
    )


@router.post(
    "/imports/{import_id}/commit",
    summary="Commit an import",
    responses=COMMIT_ERRORS,
)
def commit_import(
    user_id: UserId, import_id: ImportId, body: ImportCommit, imports: Imports, market: Market
) -> ImportCommitResponse:
    """Write a previewed import: every ticker in the file, or only the chosen ones.

    A ticker the account does not hold yet is saved with its name, exchange, type and website from
    the market provider, when it knows it.
    """
    from equicast import DuplicateImportError, UnknownImportError

    def describe(ticker: str) -> tuple[str, str, str, str] | None:
        found = market.details(ticker)
        if found is None:
            return None
        return found.name, found.exchange, found.quote_type, found.website

    try:
        result = imports.commit(user_id, import_id, body.tickers, describe)
    except UnknownImportError as exc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except DuplicateImportError as exc:
        raise HTTPException(status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(exc)) from exc
    return ImportCommitResponse(
        positions=[_position(position) for position in result.positions],
        trades_added=result.trades_added,
        duplicates_skipped=result.duplicates_skipped,
        rejected=[_invalid(row) for row in result.rejected],
    )
