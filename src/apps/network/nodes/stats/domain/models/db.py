"""Stored host observations and their collection slots."""

from datetime import datetime
from decimal import Decimal

from papilio.infra.db.schema.entity import IdentifiedEntity
from papilio.infra.db.schema.fields import (
    BigIntField,
    EnumField,
    FloatField,
    ForeignKeyField,
    NumericField,
    TimestampField,
)

from src.apps.network.nodes.info.domain.enums.status import InfoStatus


class StatModel(IdentifiedEntity):
    node_id: int = ForeignKeyField("tbl_nodes.id", ondelete="CASCADE")
    connection_revision: int = BigIntField()
    bucket_at: datetime = TimestampField()
    received_at: datetime | None = TimestampField(default=None, nullable=True)
    status: InfoStatus = EnumField(InfoStatus, length=32)
    cpu_percent: float | None = FloatField(default=None, nullable=True)
    memory_used_bytes: Decimal | None = NumericField(
        20, 0, default=None, nullable=True
    )
    memory_total_bytes: Decimal | None = NumericField(
        20, 0, default=None, nullable=True
    )
    disk_used_bytes: Decimal | None = NumericField(
        20, 0, default=None, nullable=True
    )
    disk_total_bytes: Decimal | None = NumericField(
        20, 0, default=None, nullable=True
    )
    rx_bytes_per_second: Decimal | None = NumericField(
        20, 0, default=None, nullable=True
    )
    tx_bytes_per_second: Decimal | None = NumericField(
        20, 0, default=None, nullable=True
    )
