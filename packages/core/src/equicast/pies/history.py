"""The positions a pie held over time, for charting its value."""

from __future__ import annotations

from pathlib import Path

from equicast.pies.value_series import Step, replay


class PieHistory:
    """Replay a pie's trades into the shares and cost it held on each date."""

    def __init__(self, path: Path | None = None) -> None:
        from equicast.db import AccountRepository, Database, PieRepository
        from equicast.db.pie_trades import PieTradeRepository

        database = Database(path)
        self._accounts = AccountRepository(database)
        self._pies = PieRepository(database)
        self._trades = PieTradeRepository(database)

    def steps(self, user_id: int, account_id: int, pie_id: int) -> dict[str, list[Step]]:
        """Return each symbol's position after every trade, oldest first.

        A quantity the pie holds beyond what its trades explain (moved in from the account, or an
        opening balance) is added as a buy dated ``OPENING_DATE`` at the holding's average price.

        Raises:
            UnknownAccountError: If the user has no account with this id.
            UnknownPieError: If the account has no pie with this id.
        """
        from equicast.imports import OPENING_DATE

        self._require(user_id, account_id, pie_id)
        steps = replay(self._trades.trades(pie_id))
        for held in self._pies.holdings(pie_id):
            history = steps.setdefault(held.symbol, [])
            traded = history[-1].shares if history else 0.0
            extra = held.quantity - traded
            if extra > 1e-8:
                history.insert(0, Step(OPENING_DATE, extra, extra * held.average_price))
                steps[held.symbol] = _rebase(history)
        return {symbol: history for symbol, history in steps.items() if history}

    def realised(self, user_id: int, account_id: int, pie_id: int) -> float:
        """Return the profit or loss the pie's sells have locked in.

        Raises:
            UnknownAccountError: If the user has no account with this id.
            UnknownPieError: If the account has no pie with this id.
        """
        from equicast.pies.summary import realised_profit

        self._require(user_id, account_id, pie_id)
        return realised_profit(self._trades.trades(pie_id))

    def _require(self, user_id: int, account_id: int, pie_id: int) -> None:
        from equicast.errors import UnknownAccountError, UnknownPieError

        if self._accounts.find(user_id, account_id) is None:
            raise UnknownAccountError("account not found")
        if self._pies.find(account_id, pie_id) is None:
            raise UnknownPieError("pie not found")


def _rebase(history: list[Step]) -> list[Step]:
    """Carry an opening balance forward through the later trades' own shares and cost."""
    opening = history[0]
    return [opening] + [
        Step(s.date, s.shares + opening.shares, s.cost + opening.cost) for s in history[1:]
    ]
