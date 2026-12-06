"""Importing positions from a file into an account, served under
``/api/v1/users/{user_id}/accounts/{account_id}/imports`` (preview) and
``/api/v1/users/{user_id}/imports/{import_id}/commit``."""

from functools import lru_cache
from typing import TYPE_CHECKING, Annotated, Any

from equicast import ImportStore
from equicast.imports import cost_price
from fastapi import APIRouter, Depends, HTTPException, Path, Query, status

from equicast_api.routers.v1.ids import AccountId, UserId
from equicast_api.routers.v1.market.common import Market
from equicast_api.schemas.v1 import (
    ImportCommit,
    ImportCommitResponse,
    ImportCorporateActionResponse,
    ImportInstrumentResponse,
    ImportInvalidRowResponse,
    ImportPieResponse,
    ImportPositionResponse,
    ImportPreviewRequest,
    ImportPreviewResponse,
    ImportRemap,
    ImportRunHoldingResponse,
    ImportRunPage,
    ImportRunResponse,
    ImportRunTradeResponse,
    ImportTradeResponse,
)

if TYPE_CHECKING:
    from equicast.imports import (
        CorporateAction,
        ImportInstrument,
        ImportPreview,
        InvalidRow,
        PlannedPosition,
        TradeRow,
    )

router = APIRouter(prefix="/users/{user_id}", tags=["imports"])

PREVIEW_ERRORS: dict[int | str, dict[str, Any]] = {
    status.HTTP_404_NOT_FOUND: {"description": "No such account."},
    status.HTTP_409_CONFLICT: {
        "description": "Every ticker of the file was already imported into the account."
    },
    status.HTTP_422_UNPROCESSABLE_CONTENT: {
        "description": (
            "Unknown source, unreadable file, or a file of positions while your transaction type "
            "is per transaction."
        )
    },
}
COMMIT_ERRORS: dict[int | str, dict[str, Any]] = {
    status.HTTP_404_NOT_FOUND: {"description": "No such import, or it has expired."},
    status.HTTP_409_CONFLICT: {"description": "The file was already imported into the account."},
    status.HTTP_422_UNPROCESSABLE_CONTENT: {
        "description": "A chosen ticker is not in the file, or a pie is not the account's."
    },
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
        pie_id=position.pie_id,
        currency=position.currency,
        fx_rate=position.fx_rate,
        original_price=position.original_price,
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
        fx_rate_date=row.fx_rate_date,
        average_price=cost_price(row),
        sdrt=row.sdrt,
        fx_fee=row.fx_fee,
    )


def _instrument(instrument: ImportInstrument) -> ImportInstrumentResponse:
    return ImportInstrumentResponse(
        source_ticker=instrument.source_ticker,
        isin=instrument.isin,
        currency=instrument.currency,
        symbol=instrument.symbol,
        match=instrument.match,
        candidates=instrument.candidates,
        rows=instrument.rows,
    )


def _corporate_action(action: CorporateAction) -> ImportCorporateActionResponse:
    return ImportCorporateActionResponse(
        row_number=action.row_number, ticker=action.ticker, action=action.action
    )


def _invalid(row: InvalidRow) -> ImportInvalidRowResponse:
    return ImportInvalidRowResponse(row_number=row.row_number, ticker=row.ticker, reason=row.reason)


@router.post(
    "/accounts/{account_id}/imports",
    summary="Preview an import",
    responses=PREVIEW_ERRORS,
)
def preview_import(
    user_id: UserId,
    account_id: AccountId,
    body: ImportPreviewRequest,
    imports: Imports,
    market: Market,
) -> ImportPreviewResponse:
    """Read a file and return what it would write. Nothing is saved until commit.

    Each ticker in the file is mapped to a market symbol: one you saved earlier, else one found by
    the ISIN, else a guess from the currency. `instruments` lists them with where each came from,
    so a wrong or missing one can be corrected at commit. Rows that are not trades are counted in
    `skipped`, and a split or similar on an imported instrument is in `corporate_actions`.

    A file you imported only in part can be previewed again: the tickers imported from it
    before are listed in `already_imported` and left out. It is refused (409) once every ticker
    in it has been imported.

    A file of positions is refused (422) when your transaction type is per transaction. A file of
    trades is accepted in either; with average cost, `notes` says the trades are folded into one
    position per holding.

    A trades file is replayed by date: the positions are what the trades leave, `duplicates` are
    trades already imported, and a sell larger than the quantity held on its date is listed in
    `invalid_rows`.
    """
    from equicast import DuplicateImportError, UnknownAccountError

    def find(query: str) -> list[str]:
        return [found.symbol for found in market.search(query, 5)]

    def rate(currency: str, default: str) -> float | None:
        try:
            quote = market.quote(f"{currency}{default}=X")
        except Exception:
            return None
        return quote.price if quote and quote.price > 0 else None

    def rate_on(currency: str, default: str, day: str) -> float | None:
        try:
            bars = market.history(f"{currency}{default}=X")
        except Exception:
            return None
        earlier = [bar for bar in bars if bar.day.isoformat() <= day]
        # A trade older than the history gets the first rate.
        found = earlier[-1] if earlier else (bars[0] if bars else None)
        return found.close if found and found.close > 0 else None

    try:
        preview = imports.preview(
            user_id, account_id, body.source, body.content.encode(), find, rate, rate_on
        )
    except UnknownAccountError as exc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except DuplicateImportError as exc:
        raise HTTPException(status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(exc)) from exc
    return _preview_response(preview)


def _preview_response(preview: ImportPreview) -> ImportPreviewResponse:
    return ImportPreviewResponse(
        import_id=preview.import_id,
        source=preview.source,
        kind=preview.kind,
        positions=[_position(position) for position in preview.positions],
        trades=[_trade(row) for row in preview.trades],
        duplicates=[_trade(row) for row in preview.duplicates],
        invalid_rows=[_invalid(row) for row in preview.invalid_rows],
        instruments=[_instrument(instrument) for instrument in preview.instruments],
        skipped=preview.skipped,
        corporate_actions=[_corporate_action(action) for action in preview.corporate_actions],
        notes=preview.notes,
        already_imported=preview.already_imported,
        pies=[ImportPieResponse(id=pie_id, name=name) for pie_id, name in preview.pies],
    )


@router.post(
    "/imports/{import_id}/remap",
    summary="Preview an import again with other symbols",
    responses={
        status.HTTP_404_NOT_FOUND: {"description": "No such import, or it has expired."},
        status.HTTP_422_UNPROCESSABLE_CONTENT: {
            "description": (
                "A ticker is not in the file, a symbol is invalid or a pie is not the account's."
            )
        },
    },
)
def remap_import(
    user_id: UserId, import_id: ImportId, body: ImportRemap, imports: Imports
) -> ImportPreviewResponse:
    """Work a previewed import out again with the symbols chosen so far. Nothing is saved.

    Send every symbol chosen, by the ticker as the file gives it; they apply over the suggestions
    of the first preview. The response is a preview with the same `import_id`, so the positions
    and trades match what a commit with the same `mappings` would write.
    """
    from equicast import UnknownImportError

    try:
        preview = imports.remap(user_id, import_id, body.mappings, body.destinations)
    except UnknownImportError as exc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(exc)) from exc
    return _preview_response(preview)


@router.post(
    "/imports/{import_id}/commit",
    summary="Commit an import",
    responses=COMMIT_ERRORS,
)
def commit_import(
    user_id: UserId, import_id: ImportId, body: ImportCommit, imports: Imports, market: Market
) -> ImportCommitResponse:
    """Write a previewed import: every instrument that has a symbol, or only the chosen ones.

    `mappings` sets the symbol of an instrument the preview could not match, or replaces one it
    suggested. An instrument still without a symbol is left out and listed in `unresolved`. The
    symbols used are remembered for the next import.

    `destinations` sends a symbol into one of the account's pies instead of the account: a symbol
    new to the pie starts at a 0% target (set targets before the pie is next saved), and the
    account's own holding is neither created nor changed. Each symbol goes to one place.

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
        result = imports.commit(
            user_id, import_id, body.tickers, describe, body.mappings, body.destinations
        )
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
        unresolved=result.unresolved,
    )


RunId = Annotated[int, Path(ge=1, description="The id of a confirmed import.")]
RUN_ERRORS: dict[int | str, dict[str, Any]] = {
    status.HTTP_404_NOT_FOUND: {"description": "No such import."},
}


@router.get("/import-runs", summary="List confirmed imports")
def list_import_runs(
    user_id: UserId,
    imports: Imports,
    sort: Annotated[
        str,
        Query(
            pattern="^(created_at|account_id|holdings_count|trades_count|total_value)$",
            description="The column to sort by.",
        ),
    ] = "created_at",
    descending: Annotated[bool, Query(description="Sort the largest or newest first.")] = True,
    limit: Annotated[int, Query(ge=1, le=100, description="How many imports to return.")] = 20,
    offset: Annotated[int, Query(ge=0, description="How many imports to skip.")] = 0,
) -> ImportRunPage:
    """List the imports you confirmed, newest first unless sorted otherwise, a page at a time."""
    items, total = imports.runs(user_id, sort, descending, limit, offset)
    return ImportRunPage(items=[ImportRunResponse(**item) for item in items], total=total)  # type: ignore[arg-type]


@router.get(
    "/import-runs/{run_id}/holdings",
    summary="List the holdings of an import",
    responses=RUN_ERRORS,
)
def list_import_run_holdings(
    user_id: UserId, run_id: RunId, imports: Imports
) -> list[ImportRunHoldingResponse]:
    """List the holdings an import left, as they were when it was confirmed."""
    from equicast import UnknownImportError

    try:
        found = imports.run_holdings(user_id, run_id)
    except UnknownImportError as exc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    return [ImportRunHoldingResponse(**item) for item in found]  # type: ignore[arg-type]


@router.get(
    "/import-runs/{run_id}/trades",
    summary="List the trades of an import",
    responses=RUN_ERRORS,
)
def list_import_run_trades(
    user_id: UserId, run_id: RunId, imports: Imports
) -> list[ImportRunTradeResponse]:
    """List the trades an import added, oldest first."""
    from equicast import UnknownImportError

    try:
        found = imports.run_trades(user_id, run_id)
    except UnknownImportError as exc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    return [ImportRunTradeResponse(**item) for item in found]  # type: ignore[arg-type]
