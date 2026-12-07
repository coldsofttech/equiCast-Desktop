"""The positions an account held over time, for charting its value."""

from __future__ import annotations

from typing import TYPE_CHECKING

from equicast.pies.value_series import Step, replay

if TYPE_CHECKING:
    from pathlib import Path


class AccountHistory:
    """Replay an account's trades, direct and in its pies, into the shares and cost it held."""

    def __init__(self, path: Path | None = None) -> None:
        from equicast.db import AccountRepository, Database, HoldingRepository, PieRepository
        from equicast.db.pie_trades import PieTradeRepository
        from equicast.pies.history import PieHistory

        database = Database(path)
        self._accounts = AccountRepository(database)
        self._holdings = HoldingRepository(database)
        self._pies = PieRepository(database)
        self._trades = PieTradeRepository(database)
        self._pie_history = PieHistory(path)

    def steps(self, user_id: int, account_id: int) -> dict[str, list[Step]]:
        """Return each symbol's position after every trade, oldest first.

        The direct holdings and every pie count together. A quantity a direct holding has beyond
        its trades is added as a buy dated ``OPENING_DATE`` at its average price.

        Raises:
            UnknownAccountError: If the user has no account with this id.
        """
        from equicast.imports import OPENING_DATE
        from equicast.pies.history import _rebase

        self._require(user_id, account_id)
        direct = {
            symbol.upper(): history
            for symbol, history in replay(self._trades.account_trades(account_id)).items()
        }
        for held in self._holdings.for_account(account_id):
            history = direct.setdefault(held.ticker.upper(), [])
            traded = history[-1].shares if history else 0.0
            extra = held.quantity - traded
            if extra > 1e-8:
                history.insert(0, Step(OPENING_DATE, extra, extra * held.average_price))
                direct[held.ticker.upper()] = _rebase(history)
        sources = [direct] + [
            {s.upper(): h for s, h in self._pie_history.steps(user_id, account_id, pie.id).items()}
            for pie in self._pies.for_account(account_id)
        ]
        return merge_steps(sources)

    def realised(self, user_id: int, account_id: int) -> float:
        """Return the profit or loss the account's sells, direct and in pies, have locked in.

        Raises:
            UnknownAccountError: If the user has no account with this id.
        """
        from equicast.pies.summary import realised_profit

        self._require(user_id, account_id)
        return realised_profit(self._trades.account_trades(account_id)) + sum(
            self._pie_history.realised(user_id, account_id, pie.id)
            for pie in self._pies.for_account(account_id)
        )

    def _require(self, user_id: int, account_id: int) -> None:
        from equicast.errors import UnknownAccountError

        if self._accounts.find(user_id, account_id) is None:
            raise UnknownAccountError("account not found")


def merge_steps(sources: list[dict[str, list[Step]]]) -> dict[str, list[Step]]:
    """Add the positions of several sources, so a symbol held in two places counts once, summed."""
    merged: dict[str, list[Step]] = {}
    for symbol in {symbol for source in sources for symbol in source}:
        parts = [source[symbol] for source in sources if symbol in source]
        dates = sorted({step.date for history in parts for step in history})
        merged[symbol] = [_sum(parts, date) for date in dates]
    return merged


def _sum(parts: list[list[Step]], date: str) -> Step:
    held = [step for step in (_at(history, date) for history in parts) if step is not None]
    return Step(date, sum(s.shares for s in held), sum(s.cost for s in held))


def _at(history: list[Step], date: str) -> Step | None:
    """Return the position after the last trade on or before ``date``, or ``None`` before the first."""
    found = [step for step in history if step.date <= date]
    return found[-1] if found else None


__all__ = ["AccountHistory", "merge_steps"]
