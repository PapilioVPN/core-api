"""Record the settled crypto payment identity and confirmation time.

Revision ID: 0091
Revises: 0086
"""

import sqlalchemy as sa
from alembic import op

revision = "0091"
down_revision = "0086"
branch_labels = None
depends_on = None

_TABLE = "tbl_crypto_payments"


def upgrade() -> None:
    op.add_column(_TABLE, sa.Column("payment_reference", sa.String(128)))
    op.add_column(
        _TABLE, sa.Column("confirmed_at", sa.DateTime(timezone=True))
    )


def downgrade() -> None:
    op.drop_column(_TABLE, "confirmed_at")
    op.drop_column(_TABLE, "payment_reference")
