"""The ``import_runs`` and ``import_run_holdings`` tables."""

from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column

from equicast.db.models.base import Base


class ImportRunTable(Base):
    """The ``import_runs`` table: one row per confirmed import, however much of a file it took."""

    __tablename__ = "import_runs"
    __table_args__ = ({"sqlite_autoincrement": True},)

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int]
    account_id: Mapped[int]
    batch_id: Mapped[int]
    source: Mapped[str]
    created_at: Mapped[str]
    holdings_count: Mapped[int]
    trades_count: Mapped[int]
    #: The imported trades (or, for a file of positions, the positions) in the user's currency.
    total_value: Mapped[float]


class ImportRunHoldingTable(Base):
    """The ``import_run_holdings`` table: a holding as one import run left it."""

    __tablename__ = "import_run_holdings"
    __table_args__ = ({"sqlite_autoincrement": True},)

    id: Mapped[int] = mapped_column(primary_key=True)
    run_id: Mapped[int]
    ticker: Mapped[str] = mapped_column(String(collation="NOCASE"))
    quantity: Mapped[float]
    average_price: Mapped[float]
