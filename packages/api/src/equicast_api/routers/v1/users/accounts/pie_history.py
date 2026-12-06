"""A pie's value over time, served under
``/api/v1/users/{user_id}/accounts/{account_id}/pies/{pie_id}``."""

from datetime import UTC, date, timedelta
from functools import lru_cache
from typing import TYPE_CHECKING, Annotated, Any, Literal

from equicast import PieHistory
from fastapi import APIRouter, Depends, HTTPException, Query, status

from equicast_api.routers.v1.ids import AccountId, PieId, UserId
from equicast_api.routers.v1.market.common import Market
from equicast_api.routers.v1.users.accounts.valuation import Valued
from equicast_api.schemas.v1 import (
    PieHistoryResponse,
    PieIntradayResponse,
    PieSummaryResponse,
)

if TYPE_CHECKING:
    from equicast import MarketSearch, Valuer
    from equicast.pies.value_series import Point, Priced, Step

router = APIRouter(
    prefix="/users/{user_id}/accounts/{account_id}/pies/{pie_id}", tags=["pies"]
)

ERRORS: dict[int | str, dict[str, Any]] = {
    status.HTTP_404_NOT_FOUND: {"description": "No such account or pie."},
    status.HTTP_502_BAD_GATEWAY: {"description": "The market data vendor could not be reached."},
}


@lru_cache
def get_pie_history() -> PieHistory:
    """Return the pie history reader, created once per process in the user's app data folder."""
    return PieHistory()


Histories = Annotated[PieHistory, Depends(get_pie_history)]


def _priced(
    market: "MarketSearch", valued: "Valuer", steps: "dict[str, list[Step]]", interval: str | None
) -> "dict[str, Priced]":
    """Fetch every symbol's prices and the exchange rates they need, skipping what is unknown."""
    from equicast.imports import split_currency
    from equicast.pies.value_series import Priced
    from equicast_market import MarketDataError

    valued.warm(steps)
    rates: dict[str, tuple[list[str], list[float]]] = {}

    def rate_series(major: str) -> tuple[list[str], list[float]] | None:
        if major == valued.currency:
            return [], []
        if major not in rates:
            try:
                bars = market.history(f"{major}{valued.currency}=X")
            except (MarketDataError, ValueError):
                bars = []
            rates[major] = ([b.day.isoformat() for b in bars], [b.close for b in bars])
        return rates[major] if rates[major][0] else None

    found: dict[str, Priced] = {}
    for symbol in steps:
        quoted = valued.quoted_currency(symbol)
        if quoted is None:
            continue
        major, divisor = split_currency(quoted)
        rate = rate_series(major)
        if rate is None:
            continue
        try:
            if interval is None:
                bars = market.history(symbol)
                keys = [b.day.isoformat() for b in bars]
            else:
                series = market.intraday(symbol, interval).bars
                bars, keys = series, [b.time.astimezone(UTC).isoformat() for b in series]
        except (MarketDataError, ValueError):
            continue
        if keys:
            found[symbol] = Priced(keys, [b.close / divisor for b in bars], *rate)
    return found


def _points(
    histories: PieHistory,
    market: "MarketSearch",
    valued: "Valuer",
    ids: tuple[int, int, int],
    interval: str | None,
) -> "list[Point]":
    from equicast import NotFoundError
    from equicast.imports import OPENING_DATE
    from equicast.pies.value_series import build, first_trade_date
    from equicast_market import MarketDataError

    try:
        steps = histories.steps(*ids)
        fallback = (date.today() - timedelta(days=365)).isoformat()
        start = first_trade_date(steps, OPENING_DATE) or fallback
        return build(steps, _priced(market, valued, steps, interval), start)
    except NotFoundError as exc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except MarketDataError as exc:
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc


@router.get("/value-history", summary="Get a pie's value over time", responses=ERRORS)
def get_pie_value_history(
    user_id: UserId,
    account_id: AccountId,
    pie_id: PieId,
    histories: Histories,
    market: Market,
    valued: Valued,
) -> PieHistoryResponse:
    """Return the pie's worth and cost on each trading day from its first trade, oldest first.

    Each day values the shares the pie held then at that day's close and exchange rate, in the
    user's currency. A quantity the pie holds that no trade explains counts from the first trade.
    A symbol with no known price or rate is left out of the worth, not of the cost.
    """
    points = _points(histories, market, valued, (user_id, account_id, pie_id), None)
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
    "/value-history/intraday", summary="Get a pie's value over time, intraday", responses=ERRORS
)
def get_pie_intraday_value(
    user_id: UserId,
    account_id: AccountId,
    pie_id: PieId,
    histories: Histories,
    market: Market,
    valued: Valued,
    interval: Annotated[
        Literal["1h", "5m"],
        Query(description="Bar size: hourly for six months, or five-minute for 60 days."),
    ] = "1h",
) -> PieIntradayResponse:
    """Return the pie's worth at each intraday bar the vendor has, oldest first.

    Shares and cost are those held on the bar's day; exchange rates are that day's close.
    """
    points = _points(histories, market, valued, (user_id, account_id, pie_id), interval)
    values = [p.value for p in points]
    return PieIntradayResponse(
        times=[p.key for p in points],
        open=values,
        high=values,
        low=values,
        close=values,
        invested=[p.invested for p in points],
    )


@router.get("/summary", summary="Get a pie's realised profit and today's change", responses=ERRORS)
def get_pie_summary(
    user_id: UserId,
    account_id: AccountId,
    pie_id: PieId,
    histories: Histories,
    market: Market,
    valued: Valued,
) -> PieSummaryResponse:
    """Return the profit the pie's sells locked in and its change since the previous close.

    Today's change values the shares held now at each holding's last two closes, in the user's
    currency. It is null when no holding has two closes.
    """
    from equicast import NotFoundError
    from equicast.pies.summary import day_change
    from equicast_market import MarketDataError

    try:
        steps = histories.steps(user_id, account_id, pie_id)
        realised = histories.realised(user_id, account_id, pie_id)
        change, before = day_change(steps, _priced(market, valued, steps, None))
    except NotFoundError as exc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except MarketDataError as exc:
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc
    return PieSummaryResponse(
        realised=realised,
        today_change=change if before else None,
        today_pct=change / before * 100 if before else None,
    )
