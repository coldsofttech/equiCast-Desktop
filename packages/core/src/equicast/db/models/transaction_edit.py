"""The ``transaction_edits`` table."""

from sqlalchemy.orm import Mapped, mapped_column

from equicast.db.models.base import Base


class TransactionEditTable(Base):
    """The ``transaction_edits`` table: what a trade was before each edit or delete."""

    __tablename__ = "transaction_edits"
    __table_args__ = ({"sqlite_autoincrement": True},)

    id: Mapped[int] = mapped_column(primary_key=True)
    transaction_id: Mapped[int]
    #: ``edit`` or ``delete``.
    action: Mapped[str]
    changed_at: Mapped[str]
    trade_date: Mapped[str]
    side: Mapped[str]
    quantity: Mapped[float]
    price: Mapped[float]
    fx_rate: Mapped[float | None] = mapped_column(default=None)
