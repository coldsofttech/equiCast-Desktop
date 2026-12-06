"""Running balances, realised profit or loss, filtering and sorting of a holding's trades."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from equicast.db.transactions import TradeRow

SORT_KEYS = ("date", "side", "quantity", "price", "fx_rate", "cost_price", "total_value", "balance")


def annotate(rows: list[TradeRow]) -> list[TradeRow]:
    """Add the shares held after each trade and the profit or loss a sell realised.

    Each position (the account itself, or one pie) is replayed oldest first; a sell realises its
    price against the average cost of the shares held at that moment.
    """
    held: dict[int, tuple[float, float]] = {}
    done: dict[int, TradeRow] = {}
    for row in sorted(rows, key=lambda r: (r.trade_date, r.id if r.id > 0 else -r.id)):
        quantity, average = held.get(row.pie_id, (0.0, 0.0))
        realised = None
        if row.side == "BUY":
            total = quantity + row.quantity
            average = (quantity * average + row.quantity * row.cost_price) / total
            quantity = total
        else:
            realised = (row.cost_price - average) * row.quantity
            quantity = max(quantity - row.quantity, 0.0)
        held[row.pie_id] = (quantity, average)
        done[row.id] = row._replace(balance=round(quantity, 8), realised=realised)
    return [done[row.id] for row in rows]


def _value(row: TradeRow, key: str) -> float | str:
    if key == "side":
        return row.side
    if key == "total_value":
        return row.quantity * row.cost_price
    if key == "fx_rate":
        return row.fx_rate or 0.0
    if key == "date":
        return row.trade_date
    return float(getattr(row, key))


def arrange(rows: list[TradeRow], side: str | None, sort: str, ascending: bool) -> list[TradeRow]:
    """Keep only ``side`` trades (all when ``None``) and order them by ``sort``."""
    kept = [r for r in rows if side is None or r.side == side]
    kept.sort(key=lambda r: (_value(r, sort), r.trade_date, r.id), reverse=not ascending)
    return kept
