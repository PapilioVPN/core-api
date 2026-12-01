"""Register node history with one observation per node and collection slot."""

from papilio.infra.db.table import BaseTable
from sqlalchemy import Index, UniqueConstraint

from ...domain.models.db import StatModel


class NodeStatTable(StatModel, BaseTable, table=True):
    __table_args__ = (
        UniqueConstraint("node_id", "bucket_at", name="uq_node_stats_bucket"),
        Index("ix_node_stats_expiry", "bucket_at", "id"),
    )
