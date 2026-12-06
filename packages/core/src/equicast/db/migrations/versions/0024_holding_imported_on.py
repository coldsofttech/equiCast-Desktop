"""Add the day a holding was imported and the exchange rate applied to its price.

A holding from before this migration, or one added by hand, keeps an empty date and a rate of 1.

Revision ID: 0024
Revises: 0023
"""

import sqlalchemy as sa
from alembic import op

revision = "0024"
down_revision = "0023"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "holdings", sa.Column("imported_on", sa.String(), nullable=False, server_default="")
    )
    op.add_column("holdings", sa.Column("fx_rate", sa.Float(), nullable=False, server_default="1"))


def downgrade() -> None:
    op.drop_column("holdings", "fx_rate")
    op.drop_column("holdings", "imported_on")
