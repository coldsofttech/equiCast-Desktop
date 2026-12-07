"""Reads and writes of single trades, kept in step with the holdings they add up to."""

from __future__ import annotations

from typing import TYPE_CHECKING, NamedTuple

from equicast.db.transaction_ledger import TransactionLedger
from equicast.db.transaction_view import annotate, arrange

if TYPE_CHECKING:
    from sqlalchemy.orm import Session

    from equicast.db.database import Database
    from equicast.db.models import TransactionTable


class TradeOriginal(NamedTuple):
    """What a trade was before it was first edited."""

    trade_date: str
    side: str
    quantity: float
    price: float
    fx_rate: float | None


class TradeRow(NamedTuple):
    """One trade of a holding, or its opening balance when no trades were recorded.

    An opening balance has a negative ``id``: ``-(pie_id + 1)``, ``-1`` for the account itself.
    """

    id: int
    pie_id: int
    pie_name: str
    ticker: str
    trade_date: str
    side: str
    quantity: float
    price: float
    currency: str
    fx_rate: float | None
    cost_price: float
    edited_at: str | None
    original: TradeOriginal | None
    opening: bool
    balance: float = 0.0
    realised: float | None = None


class Change(NamedTuple):
    """The values of a trade as the user gives them."""

    trade_date: str
    side: str
    quantity: float
    price: float
    fx_rate: float | None


def _cost(change: Change, currency: str, fees: float) -> float:
    """Return a share's cost in the default currency, as ``equicast.imports.cost_price`` does."""
    from equicast.imports import split_currency

    cost = change.price / split_currency(currency)[1] * (change.fx_rate or 1.0)
    if change.side == "BUY" and change.quantity:
        cost += fees / change.quantity
    return cost


class TransactionRepository(TransactionLedger):
    """List, add, edit and delete the trades of a holding."""

    def __init__(self, database: Database) -> None:
        self._database = database

    def page(
        self,
        account_id: int,
        ticker: str | None,
        limit: int,
        offset: int,
        side: str | None = None,
        sort: str = "date",
        ascending: bool = False,
        pie_id: int | None = None,
    ) -> tuple[int, list[TradeRow]]:
        """Return the trade count and one page of them, pies included, newest first by default.

        ``ticker`` limits the trades to one holding (``None`` for all) and ``pie_id`` to one pie.
        """
        from sqlalchemy import select

        from equicast.db.models import TransactionEditTable, TransactionTable

        with self._database.session() as session:
            names = self._pie_names(session, account_id)
            query = select(TransactionTable).where(
                TransactionTable.account_id == account_id,
                TransactionTable.deleted_at.is_(None),
            )
            if ticker is not None:
                query = query.where(TransactionTable.ticker == ticker)
            if pie_id is not None:
                query = query.where(TransactionTable.pie_id == pie_id)
            live = list(session.scalars(query))
            originals: dict[int, TradeOriginal] = {}
            for edit in session.scalars(
                select(TransactionEditTable)
                .where(TransactionEditTable.transaction_id.in_([t.id for t in live]))
                .order_by(TransactionEditTable.id.desc())
            ):
                originals[edit.transaction_id] = TradeOriginal(
                    edit.trade_date, edit.side, edit.quantity, edit.price, edit.fx_rate
                )
            rows = [
                TradeRow(
                    t.id,
                    t.pie_id,
                    names.get(t.pie_id, ""),
                    t.ticker,
                    t.trade_date,
                    t.side,
                    t.quantity,
                    t.price,
                    t.currency or "",
                    t.fx_rate,
                    t.price if t.cost_price is None else t.cost_price,
                    t.edited_at,
                    originals.get(t.id),
                    t.trade_date == _opening_date(),
                )
                for t in live
            ]
            rows += self._openings(
                session, account_id, ticker, names, {(t.ticker, t.pie_id) for t in live}, pie_id
            )
        rows = arrange(annotate(rows), side, sort, ascending)
        return len(rows), rows[offset : offset + limit]

    def pie_names(self, account_id: int) -> dict[int, str]:
        """Return the names of the account's pies by id."""
        with self._database.session() as session:
            return self._pie_names(session, account_id)

    def add(self, account_id: int, ticker: str, pie_id: int, change: Change, now: str) -> int:
        """Record a trade and bring the holding up to date; return the new trade's id.

        Raises:
            ValidationError: If a sell would leave a negative quantity on some date.
        """
        import uuid

        from equicast.db.models import TransactionTable

        with self._database.session() as session:
            self._keep_opening(session, account_id, ticker, pie_id)
            currency = self._currency(session, account_id, ticker)
            row = TransactionTable(
                user_id=self._user(session, account_id),
                account_id=account_id,
                pie_id=pie_id,
                ticker=ticker,
                trade_date=change.trade_date,
                side=change.side,
                quantity=change.quantity,
                price=change.price,
                currency=currency,
                fx_rate=change.fx_rate,
                cost_price=_cost(change, currency, 0.0),
                dedup_key=f"{f'pie{pie_id}:' if pie_id else ''}manual:{uuid.uuid4().hex}",
            )
            session.add(row)
            session.flush()
            self._recompute(session, account_id, ticker, pie_id)
            session.commit()
            return row.id

    def update(
        self, account_id: int, ticker: str, trade_id: int, change: Change, now: str
    ) -> int | None:
        """Change a trade, keeping what it was; return its id, or ``None`` if it is not there.

        An opening balance (negative id) becomes a recorded trade when it is changed.

        Raises:
            ValidationError: If a sell would leave a negative quantity on some date.
        """
        with self._database.session() as session:
            row = self._find(session, account_id, ticker, trade_id)
            if row is None:
                return None
            self._snapshot(session, row, "edit", now)
            fees = (row.sdrt or 0.0) + (row.fx_fee or 0.0)
            row.trade_date, row.side = change.trade_date, change.side
            row.quantity, row.price, row.fx_rate = change.quantity, change.price, change.fx_rate
            row.cost_price = _cost(change, row.currency or "", fees)
            row.edited_at = now
            self._recompute(session, account_id, ticker, row.pie_id)
            session.commit()
            return row.id

    def remove(self, account_id: int, ticker: str, trade_id: int, now: str) -> bool:
        """Delete a trade, keeping it for audit; return whether it was there.

        Raises:
            ValidationError: If a later sell would no longer have the shares it sells.
        """
        with self._database.session() as session:
            row = self._find(session, account_id, ticker, trade_id)
            if row is None:
                return False
            self._snapshot(session, row, "delete", now)
            row.deleted_at = now
            self._recompute(session, account_id, ticker, row.pie_id)
            session.commit()
            return True

    def _find(
        self, session: Session, account_id: int, ticker: str, trade_id: int
    ) -> TransactionTable | None:
        from sqlalchemy import select

        from equicast.db.models import TransactionTable

        if trade_id < 0:
            return self._open_opening(session, account_id, ticker, -trade_id - 1)
        return session.scalar(
            select(TransactionTable).where(
                TransactionTable.id == trade_id,
                TransactionTable.account_id == account_id,
                TransactionTable.ticker == ticker,
                TransactionTable.deleted_at.is_(None),
            )
        )


def _opening_date() -> str:
    from equicast.imports import OPENING_DATE

    return OPENING_DATE
