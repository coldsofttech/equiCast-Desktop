"""Reads and writes for importing positions into an account."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Iterable, Mapping

    from equicast.db.database import Database
    from equicast.imports import LedgerEntry, TradePlan


class ImportRepository:
    """Record imported files and write the positions they produce."""

    def __init__(self, database: Database) -> None:
        self._database = database

    def has_batch(self, account_id: int, source: str, file_hash: str) -> bool:
        """Return whether this file was already imported into the account."""
        from sqlalchemy import select

        from equicast.db.models import ImportBatchTable

        with self._database.session() as session:
            return (
                session.scalar(
                    select(ImportBatchTable.id).where(
                        ImportBatchTable.account_id == account_id,
                        ImportBatchTable.source == source,
                        ImportBatchTable.file_hash == file_hash,
                    )
                )
                is not None
            )

    def ledger(self, account_id: int) -> dict[str, list[LedgerEntry]]:
        """Return the trades recorded for the account, by upper-case ticker."""
        from sqlalchemy import select

        from equicast.db.models import TransactionTable
        from equicast.imports import LedgerEntry

        entries: dict[str, list[LedgerEntry]] = {}
        with self._database.session() as session:
            for row in session.scalars(
                select(TransactionTable)
                .where(TransactionTable.account_id == account_id)
                .order_by(TransactionTable.id)
            ):
                entries.setdefault(row.ticker.upper(), []).append(
                    LedgerEntry(row.trade_date, row.side, row.quantity, row.price)
                )
        return entries

    def known_trades(self, account_id: int) -> list[tuple[str, str]]:
        """Return the ``(ticker, dedup_key)`` of every trade recorded for the account."""
        from sqlalchemy import select

        from equicast.db.models import TransactionTable

        with self._database.session() as session:
            return [
                (ticker, key)
                for ticker, key in session.execute(
                    select(TransactionTable.ticker, TransactionTable.dedup_key).where(
                        TransactionTable.account_id == account_id
                    )
                )
            ]

    def apply(
        self,
        user_id: int,
        account_id: int,
        source: str,
        file_hash: str,
        row_count: int,
        positions: Iterable[tuple[str, float, float]],
        details: Mapping[str, tuple[str, str, str, str]] | None = None,
        trades: TradePlan | None = None,
    ) -> None:
        """Set each ticker's quantity and average price and record the file, all or nothing.

        A ticker the account does not hold yet is created with its quantity and price, and with the
        ``(name, exchange, instrument_type, website)`` in ``details`` if there is any. With a trade
        plan, its opening balances and trades are recorded in the ledger in the same transaction.

        Raises:
            DuplicateImportError: If the file was already imported into the account.
        """
        from datetime import UTC, datetime

        from sqlalchemy import select
        from sqlalchemy.exc import IntegrityError

        from equicast.db.models import HoldingTable, ImportBatchTable, TransactionTable
        from equicast.errors import DuplicateImportError
        from equicast.imports import OPENING_DATE, OPENING_KEY

        with self._database.session() as session:
            for ticker, quantity, average_price in positions:
                holding = session.scalar(
                    select(HoldingTable).where(
                        HoldingTable.account_id == account_id, HoldingTable.ticker == ticker
                    )
                )
                if holding is None:
                    name, exchange, instrument_type, website = (details or {}).get(
                        ticker, ("", "", "", "")
                    )
                    session.add(
                        HoldingTable(
                            account_id=account_id,
                            ticker=ticker,
                            name=name,
                            exchange=exchange,
                            instrument_type=instrument_type,
                            website=website,
                            quantity=quantity,
                            average_price=average_price,
                        )
                    )
                else:
                    holding.quantity = quantity
                    holding.average_price = average_price
            batch = ImportBatchTable(
                user_id=user_id,
                account_id=account_id,
                source=source,
                file_hash=file_hash,
                row_count=row_count,
                created_at=datetime.now(UTC).isoformat(),
            )
            session.add(batch)
            try:
                session.flush()
            except IntegrityError:
                raise DuplicateImportError("this file was already imported") from None
            if trades is not None:
                for ticker, quantity, average_price in trades.openings:
                    session.add(
                        TransactionTable(
                            user_id=user_id,
                            account_id=account_id,
                            batch_id=None,
                            ticker=ticker,
                            trade_date=OPENING_DATE,
                            side="BUY",
                            quantity=quantity,
                            price=average_price,
                            dedup_key=OPENING_KEY,
                        )
                    )
                for trade in trades.trades:
                    session.add(
                        TransactionTable(
                            user_id=user_id,
                            account_id=account_id,
                            batch_id=batch.id,
                            ticker=trade.ticker.upper(),
                            trade_date=trade.trade_date,
                            side=trade.side,
                            quantity=trade.no_of_shares,
                            price=trade.price,
                            currency=trade.currency,
                            fx_rate=trade.fx_rate,
                            sdrt=trade.sdrt,
                            fx_fee=trade.fx_fee,
                            dedup_key=trade.dedup_key,
                        )
                    )
            session.commit()
