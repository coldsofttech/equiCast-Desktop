"""Helpers that keep a holding in step with its trades, for ``TransactionRepository``."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from sqlalchemy.orm import Session

    from equicast.db.models import TransactionTable
    from equicast.db.transactions import TradeRow

_EPSILON = 1e-8


class TransactionLedger:
    """Replay a holding's live trades and write the result back to the holding."""

    @staticmethod
    def _pie_names(session: Session, account_id: int) -> dict[int, str]:
        from sqlalchemy import select

        from equicast.db.models import PieTable

        return {
            pie_id: name
            for pie_id, name in session.execute(
                select(PieTable.id, PieTable.name).where(PieTable.account_id == account_id)
            )
        }

    @staticmethod
    def _user(session: Session, account_id: int) -> int:
        from sqlalchemy import select

        from equicast.db.models import AccountTable

        found = session.scalar(select(AccountTable.user_id).where(AccountTable.id == account_id))
        return int(found or 0)

    @staticmethod
    def _currency(session: Session, account_id: int, ticker: str) -> str:
        from sqlalchemy import select

        from equicast.db.models import HoldingTable

        return (
            session.scalar(
                select(HoldingTable.currency).where(
                    HoldingTable.account_id == account_id, HoldingTable.ticker == ticker
                )
            )
            or ""
        )

    @staticmethod
    def _snapshot(session: Session, row: TransactionTable, action: str, now: str) -> None:
        """Keep the values a trade has now, before it is edited or deleted."""
        from equicast.db.models import TransactionEditTable

        if row.id is None:
            return
        session.add(
            TransactionEditTable(
                transaction_id=row.id,
                action=action,
                changed_at=now,
                trade_date=row.trade_date,
                side=row.side,
                quantity=row.quantity,
                price=row.price,
                fx_rate=row.fx_rate,
            )
        )

    def _openings(
        self,
        session: Session,
        account_id: int,
        ticker: str | None,
        names: dict[int, str],
        seen: set[tuple[str, int]],
        pie_id: int | None = None,
    ) -> list[TradeRow]:
        """Return a buy for each position (account or pie) that has no recorded trades.

        ``ticker`` limits it to one holding and ``pie_id`` to one pie (``None`` for both).
        """
        from sqlalchemy import select

        from equicast.db.models import HoldingTable, PieHoldingTable, PieTable
        from equicast.imports import OPENING_DATE, split_currency

        rows: list[TradeRow] = []
        held_by = select(HoldingTable).where(HoldingTable.account_id == account_id)
        if ticker is not None:
            held_by = held_by.where(HoldingTable.ticker == ticker)
        holdings = {h.ticker: h for h in session.scalars(held_by)}
        for holding in holdings.values() if pie_id is None else ():
            if holding.quantity > 0 and (holding.ticker, 0) not in seen:
                rate = holding.fx_rate or 1.0
                rows.append(
                    _opening(
                        0, "", holding.ticker, holding.imported_on or OPENING_DATE,
                        holding.quantity, holding.average_price,
                        holding.average_price / rate * split_currency(holding.currency)[1],
                        holding.currency, rate,
                    )
                )
        in_pies = (
            select(PieHoldingTable, PieTable.name)
            .join(PieTable, PieTable.id == PieHoldingTable.pie_id)
            .where(PieTable.account_id == account_id)
        )
        if ticker is not None:
            in_pies = in_pies.where(PieHoldingTable.symbol == ticker)
        if pie_id is not None:
            in_pies = in_pies.where(PieHoldingTable.pie_id == pie_id)
        for held, pie_name in session.execute(in_pies):
            if held.quantity > 0 and (held.symbol, held.pie_id) not in seen:
                holding = holdings.get(held.symbol)
                rows.append(
                    _opening(
                        held.pie_id, pie_name, held.symbol, OPENING_DATE, held.quantity,
                        held.average_price, held.average_price,
                        holding.currency if holding else "", None,
                    )
                )
        return rows

    def _open_opening(
        self, session: Session, account_id: int, ticker: str, pie_id: int
    ) -> TransactionTable | None:
        """Record a position's opening balance as a trade, so it can be changed or deleted."""
        from equicast.db.models import TransactionTable
        from equicast.imports import OPENING_DATE, OPENING_KEY

        names = self._pie_names(session, account_id)
        openings = self._openings(session, account_id, ticker, names, set())
        opening = next((r for r in openings if r.pie_id == pie_id), None)
        if opening is None:
            return None
        row = TransactionTable(
            user_id=self._user(session, account_id),
            account_id=account_id,
            pie_id=pie_id,
            ticker=ticker,
            trade_date=OPENING_DATE,
            side="BUY",
            quantity=opening.quantity,
            price=opening.price,
            currency=opening.currency,
            fx_rate=opening.fx_rate,
            cost_price=opening.cost_price,
            dedup_key=f"{f'pie{pie_id}:' if pie_id else ''}{OPENING_KEY}",
        )
        session.add(row)
        session.flush()
        return row

    def _keep_opening(self, session: Session, account_id: int, ticker: str, pie_id: int) -> None:
        """Record a position's opening balance before its first trade, so it is not lost."""
        from sqlalchemy import select

        from equicast.db.models import TransactionTable

        recorded = session.scalar(
            select(TransactionTable.id)
            .where(
                TransactionTable.account_id == account_id,
                TransactionTable.ticker == ticker,
                TransactionTable.pie_id == pie_id,
            )
            .limit(1)
        )
        if recorded is None:
            self._open_opening(session, account_id, ticker, pie_id)

    @staticmethod
    def _recompute(session: Session, account_id: int, ticker: str, pie_id: int) -> None:
        """Rebuild a position's quantity and average price from its live trades.

        Raises:
            ValidationError: If a sell, on its date, is larger than the shares held then.
        """
        from sqlalchemy import select

        from equicast.db.models import HoldingTable, PieHoldingTable, PieTable, TransactionTable
        from equicast.errors import ValidationError

        quantity = average = 0.0
        for t in session.scalars(
            select(TransactionTable)
            .where(
                TransactionTable.account_id == account_id,
                TransactionTable.ticker == ticker,
                TransactionTable.pie_id == pie_id,
                TransactionTable.deleted_at.is_(None),
            )
            .order_by(TransactionTable.trade_date, TransactionTable.id)
        ):
            cost = t.price if t.cost_price is None else t.cost_price
            if t.side == "BUY":
                average = (quantity * average + t.quantity * cost) / (quantity + t.quantity)
                quantity += t.quantity
            elif t.quantity - quantity > _EPSILON:
                raise ValidationError(
                    f"sells {t.quantity:g} but only {quantity:g} held on {t.trade_date}"
                )
            else:
                quantity = max(quantity - t.quantity, 0.0)
        quantity = round(quantity, 8)
        if pie_id == 0:
            holding = session.scalar(
                select(HoldingTable).where(
                    HoldingTable.account_id == account_id, HoldingTable.ticker == ticker
                )
            )
            if holding is not None:
                holding.quantity, holding.average_price = quantity, average
            return
        pie_holding = session.scalar(
            select(PieHoldingTable)
            .join(PieTable, PieTable.id == PieHoldingTable.pie_id)
            .where(PieHoldingTable.pie_id == pie_id, PieHoldingTable.symbol == ticker)
        )
        if pie_holding is None:
            session.add(
                PieHoldingTable(
                    pie_id=pie_id, symbol=ticker, quantity=quantity, average_price=average,
                    target_pct=0.0,
                )
            )
        else:
            pie_holding.quantity, pie_holding.average_price = quantity, average


def _opening(
    pie_id: int,
    pie_name: str,
    ticker: str,
    trade_date: str,
    quantity: float,
    cost_price: float,
    price: float,
    currency: str,
    fx_rate: float | None,
) -> TradeRow:
    from equicast.db.transactions import TradeRow

    return TradeRow(
        -(pie_id + 1), pie_id, pie_name, ticker, trade_date, "BUY", quantity, price, currency,
        fx_rate, cost_price, None, None, True,
    )
