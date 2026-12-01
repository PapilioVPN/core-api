"""Use the gateway identity as the primary key of its configuration.

Revision ID: 0093
Revises: 0092
"""

import sqlalchemy as sa
from alembic import op

revision = "0093"
down_revision = "0092"
branch_labels = None
depends_on = None

_TABLES = (
    ("tbl_card_gateways", "tbl_card_gateway_configs"),
    ("tbl_ipg_gateways", "tbl_ipg_configs"),
    ("tbl_crypto_gateways", "tbl_crypto_configs"),
)


def upgrade() -> None:
    for gateway, config in _TABLES:
        op.add_column(config, sa.Column("gateway_id", sa.BigInteger()))
        op.execute(
            sa.text(
                f"UPDATE {config} AS c SET gateway_id = g.id "
                f"FROM {gateway} AS g WHERE c.key = g.kind"
            )
        )
        op.alter_column(
            config, "gateway_id", existing_type=sa.BigInteger(), nullable=False
        )
        op.drop_column(config, "key")
        op.drop_column(config, "id")
        op.create_primary_key(f"{config}_pkey", config, ["gateway_id"])
        op.create_foreign_key(
            f"{config}_gateway_id_fkey",
            config,
            gateway,
            ["gateway_id"],
            ["id"],
        )


def downgrade() -> None:
    for gateway, config in _TABLES:
        op.add_column(config, sa.Column("key", sa.String(32)))
        op.add_column(
            config,
            sa.Column("id", sa.BigInteger(), sa.Identity(), nullable=False),
        )
        op.execute(
            sa.text(
                f"UPDATE {config} AS c SET key = g.kind "
                f"FROM {gateway} AS g WHERE c.gateway_id = g.id"
            )
        )
        op.alter_column(
            config, "key", existing_type=sa.String(32), nullable=False
        )
        op.drop_column(config, "gateway_id")
        op.create_primary_key(f"{config}_pkey", config, ["id"])
        unique_name = f"uq_{config}_key"
        foreign_name = f"fk_{config}_key_{gateway}"
        if config == "tbl_crypto_configs":
            unique_name = f"{config}_key_key"
            foreign_name = f"{config}_key_fkey"
        op.create_unique_constraint(unique_name, config, ["key"])
        op.create_foreign_key(foreign_name, config, gateway, ["key"], ["kind"])
