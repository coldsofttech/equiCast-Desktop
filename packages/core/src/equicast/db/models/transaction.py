"""The ``transactions`` table."""

from sqlalchemy import String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from equicast.db.models.base import Base


class TransactionTable(Base):
    """The ``transactions`` table: one row per imported trade, and one opening balance per holding
    that was already there when a per-transaction account first imported trades."""

    __tablename__ = "transactions"
    __table_args__ = (
        UniqueConstraint("account_id", "ticker", "dedup_key"),
        {"sqlite_autoincrement": True},
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int]
    account_id: Mapped[int]
    batch_id: Mapped[int | None] = mapped_column(default=None)
    #: The import run that recorded the trade; ``None`` for an opening balance or an older import.
    run_id: Mapped[int | None] = mapped_column(default=None)
    #: The pie the trade belongs to; ``0`` is the account itself. A pie's ``dedup_key`` is prefixed
    #: with ``pie<id>:`` so the same trade can be recorded in the account and in a pie.
    pie_id: Mapped[int] = mapped_column(default=0, server_default="0")
    ticker: Mapped[str] = mapped_column(String(collation="NOCASE"))
    trade_date: Mapped[str]
    side: Mapped[str]
    quantity: Mapped[float]
    price: Mapped[float]
    currency: Mapped[str | None] = mapped_column(default=None)
    fx_rate: Mapped[float | None] = mapped_column(default=None)
    #: The day of ``fx_rate`` when it was looked up at import; ``None`` when the file gave it.
    fx_rate_date: Mapped[str | None] = mapped_column(default=None)
    sdrt: Mapped[float | None] = mapped_column(default=None)
    fx_fee: Mapped[float | None] = mapped_column(default=None)
    #: The price per share in the default currency, with a buy's fees; ``None`` before it was kept.
    cost_price: Mapped[float | None] = mapped_column(default=None)
    dedup_key: Mapped[str]
    #: When the trade was last edited; ``None`` if it never was.
    edited_at: Mapped[str | None] = mapped_column(default=None)
    #: When the trade was deleted; a deleted trade stays here for audit but no longer counts.
    deleted_at: Mapped[str | None] = mapped_column(default=None)
