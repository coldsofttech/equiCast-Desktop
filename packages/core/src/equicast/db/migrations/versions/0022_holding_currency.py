"""Add a currency to holdings and a cost price to transactions.

A holding or ledger entry from before this migration keeps an empty currency and no cost price, so
it is valued as it was.

Revision ID: 0022
Revises: 0021
"""

import sqlalchemy as sa
from alembic import op

revision = "0022"
down_revision = "0021"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("holdings", sa.Column("currency", sa.String(), nullable=False, server_default=""))
    op.add_column("transactions", sa.Column("cost_price", sa.Float(), nullable=True))


def downgrade() -> None:
    op.drop_column("transactions", "cost_price")
    op.drop_column("holdings", "currency")
