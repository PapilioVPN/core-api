"""Represent durable Xray operations for the panel."""

from datetime import datetime

from papilio.schemas.outputs import BaseOutput

from ...domain.enums.operations import (
    OperationAction,
    OperationReason,
    OperationState,
)


class OperationOutput(BaseOutput):
    id: int
    node_id: int
    instance_id: str
    action: OperationAction
    state: OperationState
    reason: OperationReason | None
    applied_config_sha256: str | None
    created_at: datetime
    started_at: datetime | None
    finished_at: datetime | None
