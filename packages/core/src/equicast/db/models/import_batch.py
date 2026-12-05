"""The ``import_batches`` table."""

from sqlalchemy import UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from equicast.db.models.base import Base


class ImportBatchTable(Base):
    """The ``import_batches`` table: one row per file imported into an account."""

    __tablename__ = "import_batches"
    __table_args__ = (
        UniqueConstraint("account_id", "source", "file_hash"),
        {"sqlite_autoincrement": True},
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int]
    account_id: Mapped[int]
    source: Mapped[str]
    file_hash: Mapped[str]
    row_count: Mapped[int]
    created_at: Mapped[str]
