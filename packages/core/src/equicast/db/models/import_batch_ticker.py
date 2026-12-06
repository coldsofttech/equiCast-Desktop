"""The ``import_batch_tickers`` table."""

from sqlalchemy import String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from equicast.db.models.base import Base


class ImportBatchTickerTable(Base):
    """The ``import_batch_tickers`` table: a ticker of a file that was imported, once per file."""

    __tablename__ = "import_batch_tickers"
    __table_args__ = (UniqueConstraint("batch_id", "ticker"), {"sqlite_autoincrement": True})

    id: Mapped[int] = mapped_column(primary_key=True)
    batch_id: Mapped[int]
    ticker: Mapped[str] = mapped_column(String(collation="NOCASE"))
