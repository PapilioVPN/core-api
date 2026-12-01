"""Register the existing node table and its observation columns."""

from datetime import datetime

from papilio.infra.db.schema.fields import (
    BigIntField,
    CharField,
    TimestampField,
)
from papilio.infra.db.table import BaseTable
from sqlalchemy import Index, UniqueConstraint, text

from ...domain.models.db import NodeModel


class NodeTable(NodeModel, BaseTable, table=True):
    __table_args__ = (
        UniqueConstraint("address", "port", name="uq_nodes_endpoint"),
        Index(
            "ix_nodes_display_order", text("coalesce(sort_order, -id)"), "id"
        ),
        Index(
            "ix_nodes_probe_due",
            text("probe_started_at NULLS FIRST"),
            "id",
            postgresql_where=text("is_enabled"),
        ),
    )
    connection_revision: int = BigIntField(default=1, server_default=text("1"))
    connection_status: str = CharField(
        12, default="unchecked", server_default=text("'unchecked'")
    )
    probe_started_at: datetime | None = TimestampField(
        nullable=True, default=None
    )
    last_checked_at: datetime | None = TimestampField(
        nullable=True, default=None
    )
    last_seen_at: datetime | None = TimestampField(nullable=True, default=None)
