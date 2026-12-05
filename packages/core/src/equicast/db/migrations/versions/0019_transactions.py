"""Create the transactions table.

Revision ID: 0019
Revises: 0018
"""

import sqlalchemy as sa
from alembic import op

revision = "0019"
down_revision = "0018"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "transactions",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("account_id", sa.Integer(), nullable=False),
        sa.Column("batch_id", sa.Integer(), nullable=True),
        sa.Column("ticker", sa.String(collation="NOCASE"), nullable=False),
        sa.Column("trade_date", sa.String(), nullable=False),
        sa.Column("side", sa.String(), nullable=False),
        sa.Column("quantity", sa.Float(), nullable=False),
        sa.Column("price", sa.Float(), nullable=False),
        sa.Column("currency", sa.String(), nullable=True),
        sa.Column("fx_rate", sa.Float(), nullable=True),
        sa.Column("sdrt", sa.Float(), nullable=True),
        sa.Column("fx_fee", sa.Float(), nullable=True),
        sa.Column("dedup_key", sa.String(), nullable=False),
        sa.UniqueConstraint("account_id", "ticker", "dedup_key"),
        sqlite_autoincrement=True,
    )


def downgrade() -> None:
    op.drop_table("transactions")
