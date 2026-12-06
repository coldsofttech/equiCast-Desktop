"""Writes of the settings of a user, in one transaction."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from sqlalchemy.orm import Session

    from equicast.db.database import Database
    from equicast.db.users import UserRow
    from equicast.models.settings import GeneralSettings, MarketSettings


class SettingsRepository:
    """Store the settings of user rows."""

    def __init__(self, database: Database) -> None:
        self._database = database

    def update(
        self, user_id: int, general: GeneralSettings, market: MarketSettings
    ) -> UserRow | None:
        """Overwrite the settings and return the updated row, or ``None`` if unknown.

        Raises:
            ValidationError: If the transaction type changes while any account holds shares.
        """
        from equicast.db.models import UserTable
        from equicast.db.settings.general import apply_general
        from equicast.db.settings.market import apply_market
        from equicast.db.users import user_row

        with self._database.session() as session:
            user = session.get(UserTable, user_id)
            if user is None:
                return None
            if general.transaction_type != user.transaction_type and self._holds_shares(
                session, user_id
            ):
                from equicast.errors import ValidationError

                raise ValidationError(
                    "the transaction type cannot be changed while any account holds shares; "
                    "sell or remove them first"
                )
            apply_general(user, general)
            apply_market(user, market)
            session.commit()
            return user_row(user)

    @staticmethod
    def _holds_shares(session: Session, user_id: int) -> bool:
        """Return whether any account of the user, or any pie in one, has a quantity above 0."""
        from sqlalchemy import select

        from equicast.db.models import (
            AccountTable,
            HoldingTable,
            PieHoldingTable,
            PieTable,
        )

        in_accounts = (
            select(HoldingTable.id)
            .join(AccountTable, AccountTable.id == HoldingTable.account_id)
            .where(AccountTable.user_id == user_id, HoldingTable.quantity > 0)
        )
        in_pies = (
            select(PieHoldingTable.id)
            .join(PieTable, PieTable.id == PieHoldingTable.pie_id)
            .join(AccountTable, AccountTable.id == PieTable.account_id)
            .where(AccountTable.user_id == user_id, PieHoldingTable.quantity > 0)
        )
        return session.scalar(in_accounts.limit(1)) is not None or (
            session.scalar(in_pies.limit(1)) is not None
        )
