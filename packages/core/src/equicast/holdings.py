"""Holdings kept directly in an investment account."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from pathlib import Path

    from equicast.db import HoldingRow
    from equicast.models import Holding


def _holding(row: HoldingRow) -> Holding:
    from equicast.models import Holding

    return Holding(
        id=row.id,
        account_id=row.account_id,
        ticker=row.ticker,
        name=row.name,
        exchange=row.exchange,
        instrument_type=row.instrument_type,
        website=row.website,
        quantity=row.quantity,
        average_price=row.average_price,
        currency=row.currency,
    )


def _validate(
    ticker: str,
    texts: tuple[tuple[str, str], ...],
    quantity: float,
    average_price: float,
) -> str:
    """Return the cleaned ticker, or raise ``ValidationError`` if any detail is invalid."""
    from math import isfinite

    from equicast.config import catalog
    from equicast.errors import ValidationError

    limits = catalog.section("holding_limits", catalog.HOLDINGS)
    ticker = ticker.strip().upper()
    if not ticker:
        raise ValidationError("ticker must not be empty")
    if len(ticker) > limits["ticker"]:
        raise ValidationError(f"ticker must be at most {limits['ticker']} characters")
    for label, value in texts:
        if len(value) > limits["text"]:
            raise ValidationError(f"{label} must be at most {limits['text']} characters")
    if not isfinite(quantity) or quantity < 0:
        raise ValidationError("quantity must not be negative")
    if not isfinite(average_price) or average_price < 0:
        raise ValidationError("average price must not be negative")
    return ticker


class HoldingStore:
    """Add and list the holdings of a user's accounts."""

    def __init__(self, path: Path | None = None) -> None:
        from equicast.db import AccountRepository, Database, HoldingRepository

        database = Database(path)
        self._accounts = AccountRepository(database)
        self._holdings = HoldingRepository(database)

    def add(
        self,
        user_id: int,
        account_id: int,
        ticker: str,
        name: str = "",
        exchange: str = "",
        instrument_type: str = "",
        website: str = "",
        quantity: float = 0.0,
        average_price: float = 0.0,
    ) -> Holding:
        """Add a holding straight to one of the user's accounts.

        Raises:
            ValidationError: If the ticker is empty, a value is too long or a number is invalid.
            UnknownAccountError: If the user has no account with this id.
            HoldingExistsError: If the account already holds this ticker.
        """
        name, exchange, instrument_type, website = (
            value.strip() for value in (name, exchange, instrument_type, website)
        )
        ticker = _validate(
            ticker,
            (
                ("name", name),
                ("exchange", exchange),
                ("instrument type", instrument_type),
                ("website", website),
            ),
            quantity,
            average_price,
        )
        self._require_account(user_id, account_id)
        return _holding(
            self._holdings.add(
                account_id,
                ticker,
                name,
                exchange,
                instrument_type,
                website,
                quantity,
                average_price,
            )
        )

    def for_account(self, user_id: int, account_id: int) -> list[Holding]:
        """Return the account's holdings, oldest first.

        Raises:
            UnknownAccountError: If the user has no account with this id.
        """
        self._require_account(user_id, account_id)
        return [_holding(row) for row in self._holdings.for_account(account_id)]

    def bought(self, user_id: int, account_id: int) -> dict[str, tuple[float, float, str]]:
        """Return what the account's buys paid in each trade's own currency, by upper-case ticker.

        Raises:
            UnknownAccountError: If the user has no account with this id.
        """
        self._require_account(user_id, account_id)
        return self._holdings.bought(account_id)

    def remove(self, user_id: int, account_id: int, ticker: str) -> None:
        """Remove a holding kept directly in the account, with its trades.

        Raises:
            UnknownAccountError: If the user has no account with this id.
            UnknownHoldingError: If the account does not hold this ticker.
        """
        from equicast.errors import UnknownHoldingError

        self._require_account(user_id, account_id)
        if not self._holdings.delete(account_id, ticker.strip().upper()):
            raise UnknownHoldingError("holding not found")

    def _require_account(self, user_id: int, account_id: int) -> None:
        from equicast.errors import UnknownAccountError

        if self._accounts.find(user_id, account_id) is None:
            raise UnknownAccountError("account not found")
