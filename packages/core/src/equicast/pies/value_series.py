"""A pie's value and invested amount over time, rebuilt from its trades and the market's prices.

Each symbol's position (shares and cost) is replayed from the pie's trades, and every date or time
is valued at that position times the symbol's last known price and exchange rate. The cost basis
follows the average-cost method, so a sell takes its share of the cost away.
"""

from __future__ import annotations

from bisect import bisect_right
from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Iterable

    from equicast.db.pie_trades import PieTrade


@dataclass(frozen=True)
class Step:
    """The shares held and what they cost once the trade of ``date`` is done."""

    date: str
    shares: float
    cost: float


@dataclass(frozen=True)
class Priced:
    """A symbol's prices in the major unit of its currency, with the rate to the user's currency.

    ``keys`` are ISO dates, or ISO times for an intraday series, oldest first. ``rate_dates`` and
    ``rates`` are the exchange rate by day; both empty means the symbol is already in the user's
    currency.
    """

    keys: list[str]
    closes: list[float]
    rate_dates: list[str]
    rates: list[float]


@dataclass(frozen=True)
class Point:
    """The pie's worth and cost at one date or time."""

    key: str
    value: float
    invested: float


def replay(trades: Iterable[PieTrade]) -> dict[str, list[Step]]:
    """Return each symbol's position after every one of its trades, oldest first."""
    steps: dict[str, list[Step]] = {}
    for trade in sorted(trades, key=lambda t: t.trade_date):
        history = steps.setdefault(trade.symbol, [])
        shares, cost = (history[-1].shares, history[-1].cost) if history else (0.0, 0.0)
        if trade.side == "BUY":
            shares += trade.quantity
            cost += trade.quantity * trade.cost_price
        elif shares > 0:
            sold = min(trade.quantity, shares)
            cost -= cost * sold / shares
            shares -= sold
        history.append(Step(trade.trade_date, max(shares, 0.0), max(cost, 0.0)))
    return steps


def _last(keys: list[str], key: str) -> int:
    """Return the index of the last of ``keys`` at or before ``key``, or ``-1``."""
    return bisect_right(keys, key) - 1


def _rate(priced: Priced, day: str) -> float | None:
    if not priced.rates:
        return 1.0
    found = _last(priced.rate_dates, day)
    # A day before the vendor's first rate takes that first rate.
    return priced.rates[max(found, 0)]


def build(steps: dict[str, list[Step]], priced: dict[str, Priced], start: str) -> list[Point]:
    """Return the pie's value and cost at every key of the priced symbols from ``start`` on.

    A symbol with no price yet at a key adds only its cost. Keys where the pie holds nothing and
    cost nothing are left out.
    """
    keys = sorted({k for p in priced.values() for k in p.keys if k[:10] >= start})
    step_dates = {symbol: [s.date for s in history] for symbol, history in steps.items()}
    points: list[Point] = []
    for key in keys:
        day = key[:10]
        value = invested = 0.0
        for symbol, history in steps.items():
            at = _last(step_dates[symbol], day)
            if at < 0:
                continue
            step = history[at]
            invested += step.cost
            series = priced.get(symbol)
            if series is None or step.shares <= 0:
                continue
            found = _last(series.keys, key)
            rate = _rate(series, day)
            if found >= 0 and rate is not None:
                value += step.shares * series.closes[found] * rate
        if value > 0 or invested > 0:
            points.append(Point(key, value, invested))
    return points


def first_trade_date(steps: dict[str, list[Step]], opening: str) -> str | None:
    """Return the earliest real trade date, ignoring opening balances dated ``opening``."""
    dates = [s.date for history in steps.values() for s in history if s.date != opening]
    return min(dates) if dates else None
