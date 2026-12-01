"""Name the invoice and payment references according to their roles.

Revision ID: 0092
Revises: 0091
"""

import sqlalchemy as sa
from alembic import op

revision = "0092"
down_revision = "0091"
branch_labels = None
depends_on = None

_TABLE = "tbl_crypto_payments"


def upgrade() -> None:
    op.alter_column(_TABLE, "reference", new_column_name="invoice_ref")
    op.alter_column(_TABLE, "payment_reference", new_column_name="payment_ref")
    op.execute(
        sa.text(
            "ALTER TABLE tbl_crypto_payments "
            "RENAME CONSTRAINT uq_tbl_crypto_payments_gateway_id_reference "
            "TO uq_tbl_crypto_payments_gateway_id_invoice_ref"
        )
    )


def downgrade() -> None:
    op.alter_column(_TABLE, "invoice_ref", new_column_name="reference")
    op.alter_column(_TABLE, "payment_ref", new_column_name="payment_reference")
    op.execute(
        sa.text(
            "ALTER TABLE tbl_crypto_payments "
            "RENAME CONSTRAINT uq_tbl_crypto_payments_gateway_id_invoice_ref "
            "TO uq_tbl_crypto_payments_gateway_id_reference"
        )
    )
