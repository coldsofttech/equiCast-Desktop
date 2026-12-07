"""The store of a holding's transactions."""

from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path
from typing import TYPE_CHECKING

from equicast.transactions.validation import validate

if TYPE_CHECKING:
    from equicast.db.transactions import TradeRow
    from equicast.models.transaction import Transaction, TransactionPage


def _now() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds")


def _transaction(row: TradeRow) -> Transaction:
    from equicast.models.transaction import Transaction, TransactionOriginal

    return Transaction(
        row.id,
        row.ticker,
        row.trade_date,
        row.side,
        row.quantity,
        row.price,
        row.currency,
        row.cost_price,
        row.pie_id,
        row.pie_name,
        row.fx_rate,
        row.edited_at,
        TransactionOriginal(*row.original) if row.original else None,
        row.opening,
        row.balance,
        row.realised,
    )


class TransactionStore:
    """List, add, edit and delete the trades of a holding in a user's account."""

    def __init__(self, path: Path | None = None) -> None:
        from equicast.db import AccountRepository, Database, TransactionRepository

        database = Database(path)
        self._accounts = AccountRepository(database)
        self._trades = TransactionRepository(database)

    def for_holding(
        self,
        user_id: int,
        account_id: int,
        ticker: str,
        page: int = 1,
        size: int = 5,
        side: str | None = None,
        sort: str = "date",
        ascending: bool = False,
    ) -> TransactionPage:
        """Return one page of the holding's transactions, newest first by default, pies included.

        ``side`` keeps only ``BUY`` or ``SELL`` trades; ``sort`` is one of ``date``, ``side``,
        ``quantity``, ``price``, ``fx_rate``, ``cost_price``, ``total_value`` or ``balance``.

        Raises:
            UnknownAccountError: If the user has no account with this id.
        """
        from equicast.models.transaction import TransactionPage

        self._require_account(user_id, account_id)
        size = max(1, min(size, 100))
        total, rows = self._trades.page(
            account_id, ticker, size, (max(page, 1) - 1) * size, side, sort, ascending
        )
        return TransactionPage(total, [_transaction(row) for row in rows])

    def for_scope(
        self,
        user_id: int,
        account_id: int,
        pie_id: int | None = None,
        page: int = 1,
        size: int = 5,
        side: str | None = None,
        sort: str = "date",
        ascending: bool = False,
    ) -> TransactionPage:
        """Return one page of the trades of every holding in a pie, or in the account and its pies.

        Takes the same ``side`` and ``sort`` as :meth:`for_holding`.

        Raises:
            UnknownAccountError: If the user has no account with this id.
            NotFoundError: If the account has no pie with this id.
        """
        from equicast.errors import NotFoundError
        from equicast.models.transaction import TransactionPage

        self._require_account(user_id, account_id)
        if pie_id is not None and pie_id not in self._trades.pie_names(account_id):
            raise NotFoundError("pie not found")
        size = max(1, min(size, 100))
        total, rows = self._trades.page(
            account_id, None, size, (max(page, 1) - 1) * size, side, sort, ascending, pie_id
        )
        return TransactionPage(total, [_transaction(row) for row in rows])

    def add(
        self,
        user_id: int,
        account_id: int,
        ticker: str,
        trade_date: str,
        side: str,
        quantity: float,
        price: float,
        fx_rate: float | None = None,
        pie_id: int = 0,
    ) -> int:
        """Record a trade, in the account or one of its pies, and return its id.

        Raises:
            ValidationError: If a value is invalid or a sell would leave a negative quantity.
            UnknownAccountError: If the user has no account with this id.
        """
        from equicast.db.transactions import Change

        trade_date, side = validate(trade_date, side, quantity, price, fx_rate)
        self._require_account(user_id, account_id)
        change = Change(trade_date, side, quantity, price, fx_rate)
        return self._trades.add(account_id, ticker, pie_id, change, _now())

    def update(
        self,
        user_id: int,
        account_id: int,
        ticker: str,
        trade_id: int,
        trade_date: str,
        side: str,
        quantity: float,
        price: float,
        fx_rate: float | None = None,
    ) -> None:
        """Change a trade, keeping its earlier values for audit.

        Raises:
            ValidationError: If a value is invalid or a sell would leave a negative quantity.
            UnknownAccountError: If the user has no account with this id.
            NotFoundError: If the holding has no such trade.
        """
        from equicast.db.transactions import Change
        from equicast.errors import NotFoundError

        trade_date, side = validate(trade_date, side, quantity, price, fx_rate)
        self._require_account(user_id, account_id)
        change = Change(trade_date, side, quantity, price, fx_rate)
        if self._trades.update(account_id, ticker, trade_id, change, _now()) is None:
            raise NotFoundError("transaction not found")

    def delete(self, user_id: int, account_id: int, ticker: str, trade_id: int) -> None:
        """Delete a trade, keeping it for audit.

        Raises:
            ValidationError: If a later sell would no longer have the shares it sells.
            UnknownAccountError: If the user has no account with this id.
            NotFoundError: If the holding has no such trade.
        """
        from equicast.errors import NotFoundError

        self._require_account(user_id, account_id)
        if not self._trades.remove(account_id, ticker, trade_id, _now()):
            raise NotFoundError("transaction not found")

    def _require_account(self, user_id: int, account_id: int) -> None:
        from equicast.errors import UnknownAccountError

        if self._accounts.find(user_id, account_id) is None:
            raise UnknownAccountError("account not found")
