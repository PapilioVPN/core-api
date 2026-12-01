"""Materialized Xray instance status and request outcome."""

from dataclasses import dataclass
from datetime import datetime

from ..enums.status import InstanceState, ReadStatus


@dataclass(frozen=True, slots=True)
class InstanceStatus:
    node_id: int
    instance_id: str
    state: InstanceState
    received_at: datetime
    node_version: str | None
    xray_version: str | None
    keep_alive_expires_at: datetime | None
    applied_config_sha256: str | None


@dataclass(frozen=True, slots=True)
class StatusResult:
    status: ReadStatus
    instance: InstanceStatus | None = None
