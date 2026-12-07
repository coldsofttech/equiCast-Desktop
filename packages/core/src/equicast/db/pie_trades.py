"""Reads of the trades recorded inside a pie."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, NamedTuple

if TYPE_CHECKING:
    from equicast.db.database import Database


class PieTrade(NamedTuple):
    """One live trade of a pie, priced per share in the user's currency."""

    symbol: str
    trade_date: str
    side: str
    quantity: float
    cost_price: float


class PieTradeRepository:
    """Look up the trades of a pie."""

    def __init__(self, database: Database) -> None:
        self._database = database

    def trades(self, pie_id: int) -> list[PieTrade]:
        """Return the pie's trades that were not deleted, oldest first."""
        from equicast.db.models import TransactionTable as T

        return self._select(T.pie_id == pie_id)

    def account_trades(self, account_id: int) -> list[PieTrade]:
        """Return the trades kept straight in the account, outside any pie, oldest first."""
        from equicast.db.models import TransactionTable as T

        return self._select(T.account_id == account_id, T.pie_id == 0)

    def _select(self, *conditions: Any) -> list[PieTrade]:
        from sqlalchemy import select

        from equicast.db.models import TransactionTable as T

        with self._database.session() as session:
            rows = session.scalars(
                select(T)
                .where(*conditions, T.deleted_at.is_(None))
                .order_by(T.trade_date, T.id)
            )
            return [
                PieTrade(
                    r.ticker,
                    r.trade_date,
                    r.side,
                    r.quantity,
                    r.price if r.cost_price is None else r.cost_price,
                )
                for r in rows
            ]
