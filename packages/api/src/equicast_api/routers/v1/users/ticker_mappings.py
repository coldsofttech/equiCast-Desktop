"""Ticker mappings, served under ``/api/v1/users/{user_id}/ticker-mappings``."""

from functools import lru_cache
from typing import TYPE_CHECKING, Annotated, Any

from equicast import TickerMapper
from fastapi import APIRouter, Depends, HTTPException, Query, Response, status

from equicast_api.routers.v1.ids import MappingId, UserId
from equicast_api.schemas.v1 import TickerMappingResponse, TickerMappingUpdate

if TYPE_CHECKING:
    from equicast.db import TickerMappingRow

router = APIRouter(prefix="/users/{user_id}/ticker-mappings", tags=["ticker-mappings"])

NOT_FOUND: dict[int | str, dict[str, Any]] = {
    status.HTTP_404_NOT_FOUND: {"description": "No such mapping."}
}


@lru_cache
def get_ticker_mapper() -> TickerMapper:
    """Return the ticker mapper, created once per process in the user's app data folder."""
    return TickerMapper()


Mapper = Annotated[TickerMapper, Depends(get_ticker_mapper)]


def _response(row: TickerMappingRow) -> TickerMappingResponse:
    return TickerMappingResponse(
        id=row.id,
        source=row.source,
        source_ticker=row.source_ticker,
        isin=row.isin,
        symbol=row.symbol,
        exchange=row.exchange,
        currency=row.currency,
        updated_at=row.updated_at,
    )


@router.get("", summary="List ticker mappings")
def list_mappings(
    user_id: UserId,
    mapper: Mapper,
    q: Annotated[
        str,
        Query(max_length=40, description="Only mappings whose ticker, ISIN or symbol has this."),
    ] = "",
) -> list[TickerMappingResponse]:
    """Return the symbols you chose for a broker's tickers, so the next import reuses them."""
    return [_response(row) for row in mapper.mappings(user_id, q)]


@router.put(
    "/{mapping_id}",
    summary="Change a ticker mapping",
    responses={
        **NOT_FOUND,
        status.HTTP_422_UNPROCESSABLE_CONTENT: {"description": "Invalid symbol."},
    },
)
def update_mapping(
    user_id: UserId, mapping_id: MappingId, body: TickerMappingUpdate, mapper: Mapper
) -> TickerMappingResponse:
    """Point the broker's ticker at another symbol. Holdings already imported are not changed."""
    from equicast import UnknownTickerMappingError, ValidationError

    try:
        row = mapper.update(user_id, mapping_id, body.symbol)
    except UnknownTickerMappingError as exc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValidationError as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(exc)) from exc
    return _response(row)


@router.delete(
    "/{mapping_id}",
    summary="Delete a ticker mapping",
    status_code=status.HTTP_204_NO_CONTENT,
    responses=NOT_FOUND,
)
def delete_mapping(user_id: UserId, mapping_id: MappingId, mapper: Mapper) -> Response:
    """Forget the mapping. Holdings already imported are not changed."""
    from equicast import UnknownTickerMappingError

    try:
        mapper.delete(user_id, mapping_id)
    except UnknownTickerMappingError as exc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    return Response(status_code=status.HTTP_204_NO_CONTENT)
