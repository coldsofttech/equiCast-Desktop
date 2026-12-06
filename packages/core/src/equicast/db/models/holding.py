"""The ``holdings`` table."""

from sqlalchemy import String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from equicast.db.models.base import Base


class HoldingTable(Base):
    """The ``holdings`` table."""

    __tablename__ = "holdings"
    __table_args__ = (
        UniqueConstraint("account_id", "ticker"),
        {"sqlite_autoincrement": True},
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    account_id: Mapped[int]
    ticker: Mapped[str] = mapped_column(String(collation="NOCASE"))
    name: Mapped[str] = mapped_column(default="", server_default="")
    exchange: Mapped[str] = mapped_column(default="", server_default="")
    instrument_type: Mapped[str] = mapped_column(default="", server_default="")
    website: Mapped[str] = mapped_column(default="", server_default="")
    quantity: Mapped[float] = mapped_column(default=0.0, server_default="0")
    average_price: Mapped[float] = mapped_column(default=0.0, server_default="0")
    currency: Mapped[str] = mapped_column(default="", server_default="")
    imported_on: Mapped[str] = mapped_column(default="", server_default="")
    fx_rate: Mapped[float] = mapped_column(default=1.0, server_default="1")
