"""Pies kept in an investment account."""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING

from equicast.pies.mapping import holdings_from_rows, pie_from_row
from equicast.pies.validation import validate, validate_allocations

if TYPE_CHECKING:
    from collections.abc import Callable, Iterable

    from equicast.models import Pie, PieHolding


class PieStore:
    """Add and list the pies of a user's accounts."""

    def __init__(self, path: Path | None = None) -> None:
        from equicast.db import AccountRepository, Database, PieRepository

        database = Database(path)
        self._accounts = AccountRepository(database)
        self._pies = PieRepository(database)

    def add(
        self,
        user_id: int,
        account_id: int,
        name: str,
        description: str = "",
        icon: str | None = None,
    ) -> Pie:
        """Add a pie to one of the user's accounts.

        Raises:
            ValidationError: If the name is empty or a value is too long.
            UnknownAccountError: If the user has no account with this id.
            PieExistsError: If the account already has a pie with this name.
        """
        name, description, icon = validate(name, description, icon)
        self._require_account(user_id, account_id)
        return pie_from_row(self._pies.add(account_id, name, description, icon))

    def for_account(self, user_id: int, account_id: int) -> list[Pie]:
        """Return the account's pies, oldest first.

        Raises:
            UnknownAccountError: If the user has no account with this id.
        """
        self._require_account(user_id, account_id)
        return [pie_from_row(row) for row in self._pies.for_account(account_id)]

    def get(self, user_id: int, account_id: int, pie_id: int) -> Pie:
        """Return one of the account's pies.

        Raises:
            UnknownAccountError: If the user has no account with this id.
            UnknownPieError: If the account has no pie with this id.
        """
        from equicast.errors import UnknownPieError

        self._require_account(user_id, account_id)
        row = self._pies.find(account_id, pie_id)
        if row is None:
            raise UnknownPieError("pie not found")
        return pie_from_row(row)

    def update(
        self,
        user_id: int,
        account_id: int,
        pie_id: int,
        name: str,
        description: str = "",
        icon: str | None = None,
    ) -> Pie:
        """Store new details for a pie.

        Raises:
            ValidationError: If the name is empty or a value is too long.
            UnknownAccountError: If the user has no account with this id.
            UnknownPieError: If the account has no pie with this id.
            PieExistsError: If the account already has another pie with this name.
        """
        from equicast.errors import UnknownPieError

        name, description, icon = validate(name, description, icon)
        self._require_account(user_id, account_id)
        row = self._pies.update(account_id, pie_id, name, description, icon)
        if row is None:
            raise UnknownPieError("pie not found")
        return pie_from_row(row)

    def delete(self, user_id: int, account_id: int, pie_id: int) -> None:
        """Delete a pie and its allocations, if none of its holdings has a quantity.

        Raises:
            UnknownAccountError: If the user has no account with this id.
            UnknownPieError: If the account has no pie with this id.
            PieNotEmptyError: If a holding in the pie still has a quantity.
        """
        from equicast.errors import PieNotEmptyError

        self._require_pie(user_id, account_id, pie_id)
        if self._pies.has_quantity(pie_id):
            raise PieNotEmptyError("this pie still holds a quantity; export it before deleting")
        self._pies.delete(pie_id)

    def holdings(
        self,
        user_id: int,
        account_id: int,
        pie_id: int,
        price_of: Callable[[str], float | None] | None = None,
    ) -> list[PieHolding]:
        """Return the pie's holdings with target, actual weight and drift, oldest first.

        ``price_of`` returns the latest price of a symbol, or ``None`` if it is unknown; it is
        asked only about holdings that have a quantity.

        Raises:
            UnknownAccountError: If the user has no account with this id.
            UnknownPieError: If the account has no pie with this id.
        """
        self._require_pie(user_id, account_id, pie_id)
        return holdings_from_rows(self._pies.holdings(pie_id), price_of)

    def replace_holdings(
        self,
        user_id: int,
        account_id: int,
        pie_id: int,
        allocations: Iterable[tuple[str, float]],
        price_of: Callable[[str], float | None] | None = None,
    ) -> list[PieHolding]:
        """Store the pie's allocations as one set and return its holdings.

        The set replaces the current one: symbols already in the pie keep their quantity and
        price, new ones start at zero, and nothing is stored unless every rule holds.

        Raises:
            ValidationError: If a symbol is empty or repeated, an allocation is not above 0 and
                at most 100 with up to 2 decimals, or a non-empty set does not total 100%.
            UnknownAccountError: If the user has no account with this id.
            UnknownPieError: If the account has no pie with this id.
            PieHoldingInUseError: If a symbol left out still has a quantity.
        """
        cleaned = validate_allocations(allocations)
        self._require_pie(user_id, account_id, pie_id)
        rows = self._pies.replace_allocations(pie_id, cleaned)
        return holdings_from_rows(rows, price_of)

    def import_holding(
        self,
        user_id: int,
        account_id: int,
        pie_id: int,
        symbol: str,
        percent: float,
        price_of: Callable[[str], float | None] | None = None,
    ) -> list[PieHolding]:
        """Move a percentage of an account holding's quantity into the pie.

        The pie's targets never change; a symbol new to the pie starts at 0%.

        Raises:
            ValidationError: If the symbol or percentage is invalid, or there is no quantity.
            UnknownAccountError: If the user has no account with this id.
            UnknownPieError: If the account has no pie with this id.
            UnknownHoldingError: If the account does not hold the symbol.
        """
        return self._move(user_id, account_id, pie_id, symbol, percent, price_of, into_pie=True)

    def export_holding(
        self,
        user_id: int,
        account_id: int,
        pie_id: int,
        symbol: str,
        percent: float,
        price_of: Callable[[str], float | None] | None = None,
    ) -> list[PieHolding]:
        """Move a percentage of a pie holding's quantity into the account.

        The pie keeps the row and its target, even when its quantity reaches zero.

        Raises:
            ValidationError: If the symbol or percentage is invalid, or there is no quantity.
            UnknownAccountError: If the user has no account with this id.
            UnknownPieError: If the account has no pie with this id.
            UnknownHoldingError: If the pie does not hold the symbol.
        """
        return self._move(user_id, account_id, pie_id, symbol, percent, price_of, into_pie=False)

    def _move(
        self,
        user_id: int,
        account_id: int,
        pie_id: int,
        symbol: str,
        percent: float,
        price_of: Callable[[str], float | None] | None,
        *,
        into_pie: bool,
    ) -> list[PieHolding]:
        from math import isfinite

        from equicast.errors import ValidationError

        symbol = symbol.strip().upper()
        if not symbol:
            raise ValidationError("symbol must not be empty")
        if not isfinite(percent) or percent <= 0 or percent > 100:
            raise ValidationError("percentage must be above 0 and at most 100")
        if abs(percent * 1e8 - round(percent * 1e8)) > 1e-4:
            raise ValidationError("percentage must have at most 8 decimals")
        self._require_pie(user_id, account_id, pie_id)
        rows = self._pies.move(account_id, pie_id, symbol, percent, into_pie=into_pie)
        return holdings_from_rows(rows, price_of)

    def _require_pie(self, user_id: int, account_id: int, pie_id: int) -> None:
        from equicast.errors import UnknownPieError

        self._require_account(user_id, account_id)
        if self._pies.find(account_id, pie_id) is None:
            raise UnknownPieError("pie not found")

    def _require_account(self, user_id: int, account_id: int) -> None:
        from equicast.errors import UnknownAccountError

        if self._accounts.find(user_id, account_id) is None:
            raise UnknownAccountError("account not found")
