"""Persist accepted local Xray Starts and their confirmed observations."""

from datetime import datetime
from uuid import UUID

from papilio.infra.db.schema.entity import PersistenceEntity
from papilio.infra.db.schema.fields import (
    BigIntField,
    CharField,
    EnumField,
    ForeignKeyField,
    TimestampField,
)
from sqlmodel import Field

from ..enums.start import StartReason, StartState


class XrayStartOperationModel(PersistenceEntity):
    node_id: int = ForeignKeyField("tbl_nodes.id", ondelete="RESTRICT")
    instance_id: str = CharField(63)
    request_key: UUID = Field(nullable=False)
    connection_revision: int = BigIntField()
    state: StartState = EnumField(
        StartState, length=12, default=StartState.QUEUED
    )
    started_at: datetime | None = TimestampField(default=None, nullable=True)
    deadline_at: datetime | None = TimestampField(default=None, nullable=True)
    finished_at: datetime | None = TimestampField(default=None, nullable=True)
    reason: StartReason | None = EnumField(
        StartReason, length=32, default=None, nullable=True
    )
    applied_config_sha256: str | None = CharField(
        64, default=None, nullable=True
    )
