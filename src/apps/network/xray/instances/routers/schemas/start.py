"""Represent durable Xray Start operations for the panel."""

from datetime import datetime

from papilio.schemas.outputs import BaseOutput

from ...domain.enums.start import StartReason, StartState


class StartOutput(BaseOutput):
    id: int
    node_id: int
    instance_id: str
    state: StartState
    reason: StartReason | None
    applied_config_sha256: str | None
    created_at: datetime
    started_at: datetime | None
    finished_at: datetime | None
