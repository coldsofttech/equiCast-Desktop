"""Add the day of the exchange rate applied to an imported trade.

A trade from before this migration, or one whose file gave its own rate, keeps an empty date.

Revision ID: 0025
Revises: 0024
"""

import sqlalchemy as sa
from alembic import op

revision = "0025"
down_revision = "0024"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("transactions", sa.Column("fx_rate_date", sa.String(), nullable=True))


def downgrade() -> None:
    op.drop_column("transactions", "fx_rate_date")
