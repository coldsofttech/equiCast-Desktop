"""Create the import_batch_tickers table.

A file imported before this table existed has a batch but no tickers; it stays refused as a whole.

Revision ID: 0021
Revises: 0020
"""

import sqlalchemy as sa
from alembic import op

revision = "0021"
down_revision = "0020"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "import_batch_tickers",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("batch_id", sa.Integer(), nullable=False),
        sa.Column("ticker", sa.String(collation="NOCASE"), nullable=False),
        sa.UniqueConstraint("batch_id", "ticker"),
        sqlite_autoincrement=True,
    )


def downgrade() -> None:
    op.drop_table("import_batch_tickers")
