"""Record each confirmed import as a run, with the holdings it left and its trades.

An import from before this migration has no run.

Revision ID: 0026
Revises: 0025
"""

import sqlalchemy as sa
from alembic import op

revision = "0026"
down_revision = "0025"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "import_runs",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("account_id", sa.Integer(), nullable=False),
        sa.Column("batch_id", sa.Integer(), nullable=False),
        sa.Column("source", sa.String(), nullable=False),
        sa.Column("created_at", sa.String(), nullable=False),
        sa.Column("holdings_count", sa.Integer(), nullable=False),
        sa.Column("trades_count", sa.Integer(), nullable=False),
        sa.Column("total_value", sa.Float(), nullable=False),
        sqlite_autoincrement=True,
    )
    op.create_table(
        "import_run_holdings",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("run_id", sa.Integer(), nullable=False),
        sa.Column("ticker", sa.String(collation="NOCASE"), nullable=False),
        sa.Column("quantity", sa.Float(), nullable=False),
        sa.Column("average_price", sa.Float(), nullable=False),
        sqlite_autoincrement=True,
    )
    op.add_column("transactions", sa.Column("run_id", sa.Integer(), nullable=True))


def downgrade() -> None:
    op.drop_column("transactions", "run_id")
    op.drop_table("import_run_holdings")
    op.drop_table("import_runs")
