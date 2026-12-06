"""Reads and writes of the ``holdings`` table."""

from __future__ import annotations

from typing import TYPE_CHECKING, NamedTuple

if TYPE_CHECKING:
    from equicast.db.database import Database
    from equicast.db.models import HoldingTable


class HoldingRow(NamedTuple):
    """A ``holdings`` row."""

    id: int
    account_id: int
    ticker: str
    name: str
    exchange: str
    instrument_type: str
    website: str
    quantity: float
    average_price: float
    currency: str = ""


def _row(holding: HoldingTable) -> HoldingRow:
    return HoldingRow(
        holding.id,
        holding.account_id,
        holding.ticker,
        holding.name,
        holding.exchange,
        holding.instrument_type,
        holding.website,
        holding.quantity,
        holding.average_price,
        holding.currency,
    )


class HoldingRepository:
    """Store and look up the holdings of an account."""

    def __init__(self, database: Database) -> None:
        self._database = database

    def add(
        self,
        account_id: int,
        ticker: str,
        name: str,
        exchange: str,
        instrument_type: str,
        website: str,
        quantity: float,
        average_price: float,
    ) -> HoldingRow:
        """Insert a holding and return the stored row.

        Raises:
            HoldingExistsError: If the account already holds this ticker.
        """
        from sqlalchemy.exc import IntegrityError

        from equicast.db.models import HoldingTable
        from equicast.errors import HoldingExistsError

        holding = HoldingTable(
            account_id=account_id,
            ticker=ticker,
            name=name,
            exchange=exchange,
            instrument_type=instrument_type,
            website=website,
            quantity=quantity,
            average_price=average_price,
        )
        with self._database.session() as session:
            session.add(holding)
            try:
                session.commit()
            except IntegrityError:
                raise HoldingExistsError("this account already holds this ticker") from None
            return _row(holding)

    def for_account(self, account_id: int) -> list[HoldingRow]:
        """Return the account's holdings, oldest first."""
        from sqlalchemy import select

        from equicast.db.models import HoldingTable

        with self._database.session() as session:
            holdings = session.scalars(
                select(HoldingTable)
                .where(HoldingTable.account_id == account_id)
                .order_by(HoldingTable.id)
            )
            return [_row(holding) for holding in holdings]

    def delete_for_account(self, account_id: int) -> None:
        """Remove every holding of an account."""
        from sqlalchemy import delete

        from equicast.db.models import HoldingTable

        with self._database.session() as session:
            session.execute(delete(HoldingTable).where(HoldingTable.account_id == account_id))
            session.commit()
