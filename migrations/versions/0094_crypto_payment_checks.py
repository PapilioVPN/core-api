"""Index the scheduler's bounded selection of pending crypto invoices.

Revision ID: 0094
Revises: 0093
"""

import sqlalchemy as sa
from alembic import op

revision = "0094"
down_revision = "0093"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_index(
        "ix_tbl_crypto_payments_pending_check",
        "tbl_crypto_payments",
        ["gateway_id", "updated_at", "id"],
        postgresql_where=sa.text(
            "status = 'pending' AND invoice_ref IS NOT NULL"
        ),
    )


def downgrade() -> None:
    op.drop_index(
        "ix_tbl_crypto_payments_pending_check",
        table_name="tbl_crypto_payments",
    )
