"""An account's value over time, served under ``/api/v1/users/{user_id}/accounts/{account_id}``.

The direct holdings and every pie count together."""

from datetime import date, timedelta
from functools import lru_cache
from typing import TYPE_CHECKING, Annotated, Any, Literal

from equicast import AccountHistory
from fastapi import APIRouter, Depends, HTTPException, Query, status

from equicast_api.routers.v1.ids import AccountId, UserId
from equicast_api.routers.v1.market.common import Market
from equicast_api.routers.v1.users.accounts.pie_history import _priced
from equicast_api.routers.v1.users.accounts.valuation import Valued
from equicast_api.schemas.v1 import (
    PieHistoryResponse,
    PieIntradayResponse,
    PieSummaryResponse,
)

if TYPE_CHECKING:
    from equicast import MarketSearch, Valuer
    from equicast.pies.value_series import Point

router = APIRouter(prefix="/users/{user_id}/accounts/{account_id}", tags=["accounts"])

ERRORS: dict[int | str, dict[str, Any]] = {
    status.HTTP_404_NOT_FOUND: {"description": "No such account."},
    status.HTTP_502_BAD_GATEWAY: {"description": "The market data vendor could not be reached."},
}


@lru_cache
def get_account_history() -> AccountHistory:
    """Return the account history reader, created once per process in the user's app data folder."""
    return AccountHistory()


Histories = Annotated[AccountHistory, Depends(get_account_history)]


def _points(
    histories: AccountHistory,
    market: "MarketSearch",
    valued: "Valuer",
    ids: tuple[int, int],
    interval: str | None,
) -> "list[Point]":
    from equicast import NotFoundError, UnknownAccountError
    from equicast.imports import OPENING_DATE
    from equicast.pies.value_series import build, first_trade_date
    from equicast_market import MarketDataError

    try:
        steps = histories.steps(*ids)
        fallback = (date.today() - timedelta(days=365)).isoformat()
        start = first_trade_date(steps, OPENING_DATE) or fallback
        return build(steps, _priced(market, valued, steps, interval), start)
    except (UnknownAccountError, NotFoundError) as exc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except MarketDataError as exc:
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc


@router.get("/value-history", summary="Get an account's value over time", responses=ERRORS)
def get_account_value_history(
    user_id: UserId,
    account_id: AccountId,
    histories: Histories,
    market: Market,
    valued: Valued,
) -> PieHistoryResponse:
    """Return the account's worth and cost on each trading day from its first trade, oldest first.

    Each day values the shares the account held then at that day's close and exchange rate, in
    the user's currency. A symbol with no known price or rate is left out of the worth, not of
    the cost.
    """
    points = _points(histories, market, valued, (user_id, account_id), None)
    values = [p.value for p in points]
    return PieHistoryResponse(
        dates=[p.key for p in points],
        open=values,
        high=values,
        low=values,
        close=values,
        invested=[p.invested for p in points],
    )


@router.get(
    "/value-history/intraday",
    summary="Get an account's value over time, intraday",
    responses=ERRORS,
)
def get_account_intraday_value(
    user_id: UserId,
    account_id: AccountId,
    histories: Histories,
    market: Market,
    valued: Valued,
    interval: Annotated[
        Literal["1h", "5m"],
        Query(description="Bar size: hourly for six months, or five-minute for 60 days."),
    ] = "1h",
) -> PieIntradayResponse:
    """Return the account's worth at each intraday bar the vendor has, oldest first."""
    points = _points(histories, market, valued, (user_id, account_id), interval)
    values = [p.value for p in points]
    return PieIntradayResponse(
        times=[p.key for p in points],
        open=values,
        high=values,
        low=values,
        close=values,
        invested=[p.invested for p in points],
    )


@router.get(
    "/summary", summary="Get an account's realised profit and today's change", responses=ERRORS
)
def get_account_summary(
    user_id: UserId,
    account_id: AccountId,
    histories: Histories,
    market: Market,
    valued: Valued,
) -> PieSummaryResponse:
    """Return the profit the account's sells locked in and its change since the previous close.

    Today's change values the shares held now at each holding's last two closes, in the user's
    currency. It is null when no holding has two closes.
    """
    from equicast import NotFoundError, UnknownAccountError
    from equicast.pies.summary import day_change
    from equicast_market import MarketDataError

    try:
        steps = histories.steps(user_id, account_id)
        realised = histories.realised(user_id, account_id)
        change, before = day_change(steps, _priced(market, valued, steps, None))
    except (UnknownAccountError, NotFoundError) as exc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except MarketDataError as exc:
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc
    return PieSummaryResponse(
        realised=realised,
        today_change=change if before else None,
        today_pct=change / before * 100 if before else None,
    )
