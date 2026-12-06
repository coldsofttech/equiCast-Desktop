"""A pie's realised profit and its change since the previous close."""

from __future__ import annotations

from typing import TYPE_CHECKING

from equicast.pies.value_series import _rate

if TYPE_CHECKING:
    from collections.abc import Iterable

    from equicast.db.pie_trades import PieTrade
    from equicast.pies.value_series import Priced, Step


def realised_profit(trades: Iterable[PieTrade]) -> float:
    """Return the profit or loss the pie's sells locked in, against the average cost at the time."""
    held: dict[str, tuple[float, float]] = {}
    total = 0.0
    for trade in sorted(trades, key=lambda t: t.trade_date):
        quantity, average = held.get(trade.symbol, (0.0, 0.0))
        if trade.side == "BUY":
            bought = quantity + trade.quantity
            average = (quantity * average + trade.quantity * trade.cost_price) / bought
            quantity = bought
        else:
            sold = min(trade.quantity, quantity)
            total += (trade.cost_price - average) * sold
            quantity -= sold
        held[trade.symbol] = (quantity, average)
    return total


def day_change(steps: dict[str, list[Step]], priced: dict[str, Priced]) -> tuple[float, float]:
    """Return the pie's change since the previous close and its value then, as ``(change, before)``.

    Today's shares are valued at each symbol's last two closes and exchange rates; a symbol with
    fewer than two closes or no rate adds nothing.
    """
    change = before = 0.0
    for symbol, history in steps.items():
        series = priced.get(symbol)
        shares = history[-1].shares
        if series is None or shares <= 0 or len(series.closes) < 2:
            continue
        rate_now = _rate(series, series.keys[-1][:10])
        rate_then = _rate(series, series.keys[-2][:10])
        if rate_now is None or rate_then is None:
            continue
        now = shares * series.closes[-1] * rate_now
        then = shares * series.closes[-2] * rate_then
        change += now - then
        before += then
    return change, before


__all__ = ["day_change", "realised_profit"]
