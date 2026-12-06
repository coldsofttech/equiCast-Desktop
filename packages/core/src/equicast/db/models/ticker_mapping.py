"""The ``ticker_mappings`` table."""

from sqlalchemy import String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from equicast.db.models.base import Base


class TickerMappingTable(Base):
    """The ``ticker_mappings`` table: a broker ticker and the symbol a user chose for it."""

    __tablename__ = "ticker_mappings"
    __table_args__ = (
        UniqueConstraint("user_id", "source", "source_ticker", "isin"),
        {"sqlite_autoincrement": True},
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int]
    source: Mapped[str]
    source_ticker: Mapped[str] = mapped_column(String(collation="NOCASE"))
    isin: Mapped[str] = mapped_column(String(collation="NOCASE"), default="", server_default="")
    symbol: Mapped[str]
    exchange: Mapped[str] = mapped_column(default="", server_default="")
    currency: Mapped[str] = mapped_column(default="", server_default="")
    updated_at: Mapped[str]
