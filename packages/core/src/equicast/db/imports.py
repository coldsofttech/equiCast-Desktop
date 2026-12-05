"""Reads and writes for importing positions into an account."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Iterable, Mapping

    from equicast.db.database import Database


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

    def apply(
        self,
        user_id: int,
        account_id: int,
        source: str,
        file_hash: str,
        row_count: int,
        positions: Iterable[tuple[str, float, float]],
        details: Mapping[str, tuple[str, str, str, str]] | None = None,
    ) -> None:
        """Set each ticker's quantity and average price and record the file, all or nothing.

        A ticker the account does not hold yet is created with its quantity and price, and with the
        ``(name, exchange, instrument_type, website)`` in ``details`` if there is any.

        Raises:
            DuplicateImportError: If the file was already imported into the account.
        """
        from datetime import UTC, datetime

        from sqlalchemy import select
        from sqlalchemy.exc import IntegrityError

        from equicast.db.models import HoldingTable, ImportBatchTable
        from equicast.errors import DuplicateImportError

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
            session.add(
                ImportBatchTable(
                    user_id=user_id,
                    account_id=account_id,
                    source=source,
                    file_hash=file_hash,
                    row_count=row_count,
                    created_at=datetime.now(UTC).isoformat(),
                )
            )
            try:
                session.commit()
            except IntegrityError:
                raise DuplicateImportError("this file was already imported") from None
