"""Let a trade be edited or deleted, keeping what it was before for audit.

A deleted trade stays in ``transactions`` with ``deleted_at`` set; every change adds a row to
``transaction_edits`` holding the values the trade had before it.

Revision ID: 0027
Revises: 0026
"""

import sqlalchemy as sa
from alembic import op

revision = "0027"
down_revision = "0026"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("transactions", sa.Column("edited_at", sa.String(), nullable=True))
    op.add_column("transactions", sa.Column("deleted_at", sa.String(), nullable=True))
    op.create_table(
        "transaction_edits",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("transaction_id", sa.Integer(), nullable=False),
        sa.Column("action", sa.String(), nullable=False),
        sa.Column("changed_at", sa.String(), nullable=False),
        sa.Column("trade_date", sa.String(), nullable=False),
        sa.Column("side", sa.String(), nullable=False),
        sa.Column("quantity", sa.Float(), nullable=False),
        sa.Column("price", sa.Float(), nullable=False),
        sa.Column("fx_rate", sa.Float(), nullable=True),
        sqlite_autoincrement=True,
    )


def downgrade() -> None:
    op.drop_table("transaction_edits")
    op.drop_column("transactions", "deleted_at")
    op.drop_column("transactions", "edited_at")
