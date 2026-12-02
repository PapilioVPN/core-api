"""Persist requested Xray operations and their observed outcomes."""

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
from sqlalchemy import text
from sqlmodel import Field

from ..enums.operations import OperationAction, OperationReason, OperationState


class XrayOperationModel(PersistenceEntity):
    node_id: int = ForeignKeyField("tbl_nodes.id", ondelete="RESTRICT")
    instance_id: str = CharField(63)
    request_key: UUID = Field(nullable=False)
    connection_revision: int = BigIntField()
    action: OperationAction = EnumField(
        OperationAction, length=12, server_default=text("'start'")
    )
    state: OperationState = EnumField(
        OperationState, length=12, default=OperationState.QUEUED
    )
    started_at: datetime | None = TimestampField(default=None, nullable=True)
    deadline_at: datetime | None = TimestampField(default=None, nullable=True)
    finished_at: datetime | None = TimestampField(default=None, nullable=True)
    reason: OperationReason | None = EnumField(
        OperationReason, length=32, default=None, nullable=True
    )
    applied_config_sha256: str | None = CharField(
        64, default=None, nullable=True
    )
