"""Store bounded host history for managed nodes.

Revision ID: 0095
Revises: 0094
"""

import sqlalchemy as sa
from alembic import op

revision = "0095"
down_revision = "0094"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "tbl_node_stats",
        sa.Column("id", sa.BigInteger(), sa.Identity(), primary_key=True),
        sa.Column(
            "node_id",
            sa.BigInteger(),
            sa.ForeignKey("tbl_nodes.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("connection_revision", sa.BigInteger(), nullable=False),
        sa.Column("bucket_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("received_at", sa.DateTime(timezone=True)),
        sa.Column("status", sa.String(32), nullable=False),
        sa.Column("cpu_percent", sa.Float()),
        sa.Column("memory_used_bytes", sa.Numeric(20, 0)),
        sa.Column("memory_total_bytes", sa.Numeric(20, 0)),
        sa.Column("disk_used_bytes", sa.Numeric(20, 0)),
        sa.Column("disk_total_bytes", sa.Numeric(20, 0)),
        sa.Column("rx_bytes_per_second", sa.Numeric(20, 0)),
        sa.Column("tx_bytes_per_second", sa.Numeric(20, 0)),
        sa.UniqueConstraint(
            "node_id", "bucket_at", name="uq_node_stats_bucket"
        ),
    )
    op.create_index(
        "ix_node_stats_expiry", "tbl_node_stats", ["bucket_at", "id"]
    )


def downgrade() -> None:
    op.drop_table("tbl_node_stats")
