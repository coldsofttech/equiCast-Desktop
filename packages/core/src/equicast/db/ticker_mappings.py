"""Reads and writes of the ``ticker_mappings`` table."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Iterable

    from sqlalchemy.orm import Session

    from equicast.db.database import Database
    from equicast.db.models import TickerMappingTable


@dataclass(frozen=True)
class TickerMappingRow:
    """A saved mapping from a broker's ticker to a market symbol."""

    id: int
    source: str
    source_ticker: str
    isin: str
    symbol: str
    exchange: str
    currency: str
    updated_at: str


def _row(table: TickerMappingTable) -> TickerMappingRow:
    return TickerMappingRow(
        table.id,
        table.source,
        table.source_ticker,
        table.isin,
        table.symbol,
        table.exchange,
        table.currency,
        table.updated_at,
    )


def add_mappings(
    session: Session,
    user_id: int,
    source: str,
    mappings: Iterable[tuple[str, str, str, str, str]],
) -> None:
    """Add or update ``(source_ticker, isin, symbol, exchange, currency)`` mappings in a session.

    The caller commits, so the mappings can be part of a larger transaction.
    """
    from datetime import UTC, datetime

    from sqlalchemy import select

    from equicast.db.models import TickerMappingTable

    now = datetime.now(UTC).isoformat()
    for ticker, isin, symbol, exchange, currency in mappings:
        existing = session.scalar(
            select(TickerMappingTable).where(
                TickerMappingTable.user_id == user_id,
                TickerMappingTable.source == source,
                TickerMappingTable.source_ticker == ticker,
                TickerMappingTable.isin == isin,
            )
        )
        if existing is None:
            session.add(
                TickerMappingTable(
                    user_id=user_id,
                    source=source,
                    source_ticker=ticker,
                    isin=isin,
                    symbol=symbol,
                    exchange=exchange,
                    currency=currency,
                    updated_at=now,
                )
            )
        else:
            existing.symbol = symbol
            existing.exchange = exchange
            existing.currency = currency
            existing.updated_at = now


class TickerMappingRepository:
    """Store and look up the symbols a user mapped a broker's tickers to."""

    def __init__(self, database: Database) -> None:
        self._database = database

    def saved(self, user_id: int, source: str) -> dict[tuple[str, str], str]:
        """Return the user's symbols for a source, keyed by upper-case ``(ticker, isin)``."""
        from sqlalchemy import select

        from equicast.db.models import TickerMappingTable

        with self._database.session() as session:
            return {
                (row.source_ticker.upper(), row.isin.upper()): row.symbol
                for row in session.scalars(
                    select(TickerMappingTable).where(
                        TickerMappingTable.user_id == user_id, TickerMappingTable.source == source
                    )
                )
            }

    def upsert(
        self,
        user_id: int,
        source: str,
        mappings: Iterable[tuple[str, str, str, str, str]],
    ) -> None:
        """Save ``(source_ticker, isin, symbol, exchange, currency)`` mappings, all or nothing."""
        with self._database.session() as session:
            add_mappings(session, user_id, source, mappings)
            session.commit()

    def for_user(self, user_id: int, query: str = "") -> list[TickerMappingRow]:
        """Return the user's mappings, ordered by broker ticker; ``query`` matches a part of it."""
        from sqlalchemy import or_, select

        from equicast.db.models import TickerMappingTable

        statement = select(TickerMappingTable).where(TickerMappingTable.user_id == user_id)
        query = query.strip()
        if query:
            like = f"%{query}%"
            statement = statement.where(
                or_(
                    TickerMappingTable.source_ticker.ilike(like),
                    TickerMappingTable.symbol.ilike(like),
                    TickerMappingTable.isin.ilike(like),
                )
            )
        with self._database.session() as session:
            return [
                _row(row)
                for row in session.scalars(
                    statement.order_by(TickerMappingTable.source_ticker, TickerMappingTable.id)
                )
            ]

    def set_symbol(self, user_id: int, mapping_id: int, symbol: str) -> TickerMappingRow | None:
        """Change a mapping's symbol; return it, or ``None`` if the user has no such mapping."""
        from datetime import UTC, datetime

        from sqlalchemy import select

        from equicast.db.models import TickerMappingTable

        with self._database.session() as session:
            row = session.scalar(
                select(TickerMappingTable).where(
                    TickerMappingTable.user_id == user_id, TickerMappingTable.id == mapping_id
                )
            )
            if row is None:
                return None
            row.symbol = symbol
            row.exchange = ""
            row.updated_at = datetime.now(UTC).isoformat()
            session.commit()
            return _row(row)

    def delete(self, user_id: int, mapping_id: int) -> bool:
        """Remove a mapping; return whether there was one."""
        from sqlalchemy import select

        from equicast.db.models import TickerMappingTable

        with self._database.session() as session:
            row = session.scalar(
                select(TickerMappingTable).where(
                    TickerMappingTable.user_id == user_id, TickerMappingTable.id == mapping_id
                )
            )
            if row is None:
                return False
            session.delete(row)
            session.commit()
            return True
