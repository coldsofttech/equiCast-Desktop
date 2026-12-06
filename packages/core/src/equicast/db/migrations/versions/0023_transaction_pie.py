"""Add the pie a ledger entry belongs to.

An entry from before this migration has pie ``0``, the account itself.

Revision ID: 0023
Revises: 0022
"""

import sqlalchemy as sa
from alembic import op

revision = "0023"
down_revision = "0022"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "transactions", sa.Column("pie_id", sa.Integer(), nullable=False, server_default="0")
    )


def downgrade() -> None:
    op.drop_column("transactions", "pie_id")
