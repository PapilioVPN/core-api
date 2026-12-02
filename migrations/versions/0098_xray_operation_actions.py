"""Track Start and Stop in the same Xray operation table.

Revision ID: 0098
Revises: 0097
"""

import sqlalchemy as sa
from alembic import op

revision = "0098"
down_revision = "0097"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.rename_table("tbl_xray_start_operations", "tbl_xray_operations")
    op.add_column(
        "tbl_xray_operations",
        sa.Column(
            "action", sa.String(12), nullable=False, server_default="start"
        ),
    )
    op.execute(
        "ALTER TABLE tbl_xray_operations RENAME CONSTRAINT "
        "uq_xray_start_op_key TO uq_xray_op_key"
    )
    op.execute(
        "ALTER INDEX uq_xray_start_op_active RENAME TO uq_xray_op_active"
    )


def downgrade() -> None:
    op.rename_table("tbl_xray_operations", "tbl_xray_start_operations")
    op.execute(
        """
        DO $$
        BEGIN
            IF EXISTS (
                SELECT 1 FROM tbl_xray_start_operations WHERE action <> 'start'
            ) THEN
                RAISE EXCEPTION 'Xray Stop operations prevent this downgrade';
            END IF;
        END
        $$;
        """
    )
    op.drop_column("tbl_xray_start_operations", "action")
    op.execute(
        "ALTER TABLE tbl_xray_start_operations RENAME CONSTRAINT "
        "uq_xray_op_key TO uq_xray_start_op_key"
    )
    op.execute(
        "ALTER INDEX uq_xray_op_active RENAME TO uq_xray_start_op_active"
    )
