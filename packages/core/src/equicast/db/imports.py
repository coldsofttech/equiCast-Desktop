"""Reads and writes for importing positions into an account."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Iterable, Mapping

    from equicast.db.database import Database
    from equicast.imports import LedgerEntry, TradePlan


def _pie_prefix(pie_id: int) -> str:
    """Return what a pie's ledger keys start with; the account's keys have no prefix."""
    return f"pie{pie_id}:" if pie_id else ""


class ImportRepository:
    """Record imported files and write the positions they produce."""

    def __init__(self, database: Database) -> None:
        self._database = database

    def imported_tickers(self, account_id: int, source: str, file_hash: str) -> set[str] | None:
        """Return the upper-case tickers already imported from this file, or ``None`` if none were.

        An empty set means the file was imported before tickers were recorded, so all of it counts
        as imported.
        """
        from sqlalchemy import select

        from equicast.db.models import ImportBatchTable, ImportBatchTickerTable

        with self._database.session() as session:
            batch_id = session.scalar(
                select(ImportBatchTable.id).where(
                    ImportBatchTable.account_id == account_id,
                    ImportBatchTable.source == source,
                    ImportBatchTable.file_hash == file_hash,
                )
            )
            if batch_id is None:
                return None
            return {
                ticker.upper()
                for ticker in session.scalars(
                    select(ImportBatchTickerTable.ticker).where(
                        ImportBatchTickerTable.batch_id == batch_id
                    )
                )
            }

    def runs(
        self,
        user_id: int,
        sort: str = "created_at",
        descending: bool = True,
        limit: int = 20,
        offset: int = 0,
    ) -> tuple[list[dict[str, object]], int]:
        """Return a page of the user's import runs, and how many there are in all.

        ``sort`` is a column of the run: ``created_at``, ``account_id``, ``holdings_count``,
        ``trades_count`` or ``total_value``; the newest run breaks a tie.
        """
        from sqlalchemy import func, select

        from equicast.db.models import ImportRunTable

        columns = {
            "created_at": ImportRunTable.created_at,
            "account_id": ImportRunTable.account_id,
            "holdings_count": ImportRunTable.holdings_count,
            "trades_count": ImportRunTable.trades_count,
            "total_value": ImportRunTable.total_value,
        }
        column = columns.get(sort, ImportRunTable.created_at)
        mine = ImportRunTable.user_id == user_id
        with self._database.session() as session:
            total = session.scalar(select(func.count()).select_from(ImportRunTable).where(mine))
            rows = session.scalars(
                select(ImportRunTable)
                .where(mine)
                .order_by(column.desc() if descending else column.asc(), ImportRunTable.id.desc())
                .limit(limit)
                .offset(offset)
            ).all()
            return [
                {
                    "id": r.id,
                    "account_id": r.account_id,
                    "source": r.source,
                    "created_at": r.created_at,
                    "holdings_count": r.holdings_count,
                    "trades_count": r.trades_count,
                    "total_value": r.total_value,
                }
                for r in rows
            ], total or 0

    def run_holdings(self, user_id: int, run_id: int) -> list[dict[str, object]] | None:
        """Return the holdings a run left, or ``None`` if the user has no such run."""
        from sqlalchemy import select

        from equicast.db.models import ImportRunHoldingTable, ImportRunTable

        with self._database.session() as session:
            owned = session.scalar(
                select(ImportRunTable.id).where(
                    ImportRunTable.id == run_id, ImportRunTable.user_id == user_id
                )
            )
            if owned is None:
                return None
            return [
                {"ticker": h.ticker, "quantity": h.quantity, "average_price": h.average_price}
                for h in session.scalars(
                    select(ImportRunHoldingTable)
                    .where(ImportRunHoldingTable.run_id == run_id)
                    .order_by(ImportRunHoldingTable.ticker)
                )
            ]

    def run_trades(self, user_id: int, run_id: int) -> list[dict[str, object]] | None:
        """Return the trades a run added, oldest first, or ``None`` if the user has no such run."""
        from sqlalchemy import select

        from equicast.db.models import ImportRunTable, TransactionTable

        with self._database.session() as session:
            owned = session.scalar(
                select(ImportRunTable.id).where(
                    ImportRunTable.id == run_id, ImportRunTable.user_id == user_id
                )
            )
            if owned is None:
                return None
            return [
                {
                    "ticker": t.ticker,
                    "trade_date": t.trade_date,
                    "side": t.side,
                    "quantity": t.quantity,
                    "price": t.price,
                    "currency": t.currency,
                    "fx_rate": t.fx_rate,
                    "fx_rate_date": t.fx_rate_date,
                    "sdrt": t.sdrt,
                    "fx_fee": t.fx_fee,
                    "cost_price": t.cost_price,
                    "pie_id": t.pie_id,
                }
                for t in session.scalars(
                    select(TransactionTable)
                    .where(
                        TransactionTable.run_id == run_id, TransactionTable.deleted_at.is_(None)
                    )
                    .order_by(TransactionTable.trade_date, TransactionTable.id)
                )
            ]

    def ledger(self, account_id: int, pie_id: int = 0) -> dict[str, list[LedgerEntry]]:
        """Return the trades recorded for the account (or one of its pies), by upper-case ticker."""
        from sqlalchemy import select

        from equicast.db.models import TransactionTable
        from equicast.imports import LedgerEntry

        entries: dict[str, list[LedgerEntry]] = {}
        with self._database.session() as session:
            for row in session.scalars(
                select(TransactionTable)
                .where(
                    TransactionTable.account_id == account_id,
                    TransactionTable.pie_id == pie_id,
                    TransactionTable.deleted_at.is_(None),
                )
                .order_by(TransactionTable.id)
            ):
                entries.setdefault(row.ticker.upper(), []).append(
                    LedgerEntry(
                        row.trade_date,
                        row.side,
                        row.quantity,
                        row.price if row.cost_price is None else row.cost_price,
                    )
                )
        return entries

    def known_trades(self, account_id: int, pie_id: int = 0) -> list[tuple[str, str]]:
        """Return the ``(ticker, dedup_key)`` of every trade recorded for the account or a pie."""
        from sqlalchemy import select

        from equicast.db.models import TransactionTable

        with self._database.session() as session:
            return [
                (ticker, key.removeprefix(_pie_prefix(pie_id)))
                for ticker, key in session.execute(
                    select(TransactionTable.ticker, TransactionTable.dedup_key).where(
                        TransactionTable.account_id == account_id,
                        TransactionTable.pie_id == pie_id,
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
        file_tickers: Iterable[str] = (),
        mapping_source: str = "",
        mappings: Iterable[tuple[str, str, str, str, str]] = (),
        currencies: Mapping[str, str] | None = None,
        pie_positions: Iterable[tuple[int, str, float, float]] = (),
        pie_trades: Mapping[int, TradePlan] | None = None,
        fx_rates: Mapping[str, float] | None = None,
    ) -> None:
        """Set each ticker's quantity and average price and record the file, all or nothing.

        A ticker the account does not hold yet is created with its quantity and price, and with the
        ``(name, exchange, instrument_type, website)`` in ``details`` if there is any. With a trade
        plan, its opening balances and trades are recorded in the ledger in the same transaction.

        The file is recorded once per account, with ``file_tickers`` (the tickers as the file gives
        them) that this call imported, so the rest can be imported from it later. ``mappings`` are
        saved under ``mapping_source`` in the same transaction, so a failed import saves none.
        ``currencies`` gives a ticker its instrument's currency; a holding that already has one
        keeps it. ``fx_rates`` gives a ticker the rate applied to its price, saved with the holding.

        ``pie_positions`` are ``(pie_id, symbol, quantity, average_price)`` set the same way in
        pies; a symbol new to a pie starts with a 0% target. ``pie_trades`` are the ledger entries
        of each pie, recorded in the same transaction.

        Raises:
            DuplicateImportError: If any of ``file_tickers`` was already imported from the file.
        """
        from datetime import UTC, datetime

        from sqlalchemy import select
        from sqlalchemy.exc import IntegrityError

        from equicast.db.models import (
            HoldingTable,
            ImportBatchTable,
            ImportBatchTickerTable,
            ImportRunHoldingTable,
            ImportRunTable,
            PieHoldingTable,
            TransactionTable,
        )
        from equicast.db.ticker_mappings import add_mappings
        from equicast.errors import DuplicateImportError
        from equicast.imports import OPENING_DATE, OPENING_KEY, PROVIDERS, cost_price

        imported_on = (
            datetime.now(UTC).date().isoformat() if PROVIDERS[source].kind != "trades" else ""
        )
        positions = list(positions)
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
                            currency=(currencies or {}).get(ticker, ""),
                            imported_on=imported_on,
                            fx_rate=(fx_rates or {}).get(ticker, 1.0),
                        )
                    )
                else:
                    holding.quantity = quantity
                    holding.average_price = average_price
                    holding.fx_rate = (fx_rates or {}).get(ticker, holding.fx_rate)
                    holding.currency = holding.currency or (currencies or {}).get(ticker, "")
            batch = session.scalar(
                select(ImportBatchTable).where(
                    ImportBatchTable.account_id == account_id,
                    ImportBatchTable.source == source,
                    ImportBatchTable.file_hash == file_hash,
                )
            )
            if batch is None:
                batch = ImportBatchTable(
                    user_id=user_id,
                    account_id=account_id,
                    source=source,
                    file_hash=file_hash,
                    row_count=row_count,
                    created_at=datetime.now(UTC).isoformat(),
                )
                session.add(batch)
            else:
                batch.row_count += row_count
            try:
                session.flush()
                for ticker in dict.fromkeys(t.upper() for t in file_tickers):
                    session.add(ImportBatchTickerTable(batch_id=batch.id, ticker=ticker))
                session.flush()
            except IntegrityError:
                raise DuplicateImportError("this file was already imported") from None
            plans = dict(pie_trades or {})
            if trades is not None:
                plans[0] = trades
            planned_trades = [trade for plan in plans.values() for trade in plan.trades]
            run = ImportRunTable(
                user_id=user_id,
                account_id=account_id,
                batch_id=batch.id,
                source=source,
                created_at=datetime.now(UTC).isoformat(),
                holdings_count=len(positions),
                trades_count=len(planned_trades),
                total_value=round(
                    sum(t.no_of_shares * cost_price(t) for t in planned_trades)
                    if planned_trades
                    else sum(quantity * price for _, quantity, price in positions),
                    2,
                ),
            )
            session.add(run)
            session.flush()
            for ticker, quantity, average_price in positions:
                session.add(
                    ImportRunHoldingTable(
                        run_id=run.id, ticker=ticker, quantity=quantity, average_price=average_price
                    )
                )
            for pie_id, symbol, quantity, average_price in pie_positions:
                in_pie = session.scalar(
                    select(PieHoldingTable).where(
                        PieHoldingTable.pie_id == pie_id, PieHoldingTable.symbol == symbol
                    )
                )
                if in_pie is None:
                    session.add(
                        PieHoldingTable(
                            pie_id=pie_id,
                            symbol=symbol,
                            target_pct=0.0,
                            quantity=quantity,
                            average_price=average_price,
                        )
                    )
                else:
                    in_pie.quantity = quantity
                    in_pie.average_price = average_price
            for pie_id, plan in plans.items():
                prefix = _pie_prefix(pie_id)
                for ticker, quantity, average_price in plan.openings:
                    session.add(
                        TransactionTable(
                            user_id=user_id,
                            account_id=account_id,
                            batch_id=None,
                            pie_id=pie_id,
                            ticker=ticker,
                            trade_date=OPENING_DATE,
                            side="BUY",
                            quantity=quantity,
                            price=average_price,
                            cost_price=average_price,
                            dedup_key=prefix + OPENING_KEY,
                        )
                    )
                for trade in plan.trades:
                    session.add(
                        TransactionTable(
                            user_id=user_id,
                            account_id=account_id,
                            batch_id=batch.id,
                            run_id=run.id,
                            pie_id=pie_id,
                            ticker=trade.ticker.upper(),
                            trade_date=trade.trade_date,
                            side=trade.side,
                            quantity=trade.no_of_shares,
                            price=trade.price,
                            currency=trade.currency,
                            fx_rate=trade.fx_rate,
                            fx_rate_date=trade.fx_rate_date,
                            sdrt=trade.sdrt,
                            fx_fee=trade.fx_fee,
                            cost_price=cost_price(trade),
                            dedup_key=prefix + trade.dedup_key,
                        )
                    )
            add_mappings(session, user_id, mapping_source, mappings)
            session.commit()
