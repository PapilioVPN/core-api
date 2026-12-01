"""Register durable local Xray Start operations."""

from papilio.infra.db.table import BaseTable
from sqlalchemy import Index, UniqueConstraint, text

from ...domain.models.db import XrayStartOperationModel


class XrayStartOperationTable(XrayStartOperationModel, BaseTable, table=True):
    __table_args__ = (
        UniqueConstraint(
            "node_id",
            "instance_id",
            "request_key",
            name="uq_xray_start_op_key",
        ),
        Index(
            "uq_xray_start_op_active",
            "node_id",
            "instance_id",
            unique=True,
            postgresql_where=text("state IN ('queued', 'running')"),
        ),
    )
