"""Allow the registry to archive nodes while retaining their history.

Revision ID: 0096
Revises: 0095
"""

import sqlalchemy as sa
from alembic import op

revision = "0096"
down_revision = "0095"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "tbl_nodes", sa.Column("archived_at", sa.DateTime(timezone=True))
    )


def downgrade() -> None:
    op.drop_column("tbl_nodes", "archived_at")
