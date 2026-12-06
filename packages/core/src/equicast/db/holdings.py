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

    def bought(self, account_id: int) -> dict[str, tuple[float, float, str]]:
        """Return what the account's buys paid, by upper-case ticker, in the currency of each trade.

        Each value is the shares bought, their price in the trade's major currency (fees left
        out) and that currency. A ticker whose buys are in more than one currency, or whose
        trades have no currency, is left out.
        """
        from sqlalchemy import select

        from equicast.db.models import TransactionTable
        from equicast.imports import split_currency

        totals: dict[str, tuple[float, float, str]] = {}
        skipped: set[str] = set()
        with self._database.session() as session:
            for row in session.scalars(
                select(TransactionTable).where(
                    TransactionTable.account_id == account_id,
                    TransactionTable.pie_id == 0,
                    TransactionTable.side == "BUY",
                    TransactionTable.deleted_at.is_(None),
                )
            ):
                ticker = row.ticker.upper()
                major, divisor = split_currency(row.currency or "")
                if not major or ticker in skipped:
                    skipped.add(ticker)
                    continue
                shares, amount, currency = totals.get(ticker, (0.0, 0.0, major))
                if currency != major:
                    skipped.add(ticker)
                    continue
                totals[ticker] = (
                    shares + row.quantity,
                    amount + row.quantity * row.price / divisor,
                    major,
                )
        return {ticker: total for ticker, total in totals.items() if ticker not in skipped}

    def delete_for_account(self, account_id: int) -> None:
        """Remove every holding of an account."""
        from sqlalchemy import delete

        from equicast.db.models import HoldingTable

        with self._database.session() as session:
            session.execute(delete(HoldingTable).where(HoldingTable.account_id == account_id))
            session.commit()

    def delete(self, account_id: int, ticker: str) -> bool:
        """Remove a holding kept directly in an account, with its trades.

        Trades of the same ticker inside a pie are left alone. Return whether a holding was removed.
        """
        from sqlalchemy import delete

        from equicast.db.models import HoldingTable, TransactionTable

        with self._database.session() as session:
            session.execute(
                delete(TransactionTable).where(
                    TransactionTable.account_id == account_id,
                    TransactionTable.pie_id == 0,
                    TransactionTable.ticker == ticker,
                )
            )
            result = session.execute(
                delete(HoldingTable).where(
                    HoldingTable.account_id == account_id, HoldingTable.ticker == ticker
                )
            )
            session.commit()
            return int(getattr(result, "rowcount", 0)) > 0
