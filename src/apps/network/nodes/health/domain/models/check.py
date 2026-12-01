"""The selected registry revision and its last known readiness."""

from dataclasses import dataclass, field
from datetime import datetime

from ..enums.status import HealthStatus


@dataclass(frozen=True, slots=True)
class HealthTarget:
    id: int
    address: str
    port: int
    is_enabled: bool
    revision: int
    timeout: int
    ciphertext: str | None = field(repr=False)
    ca_pem: str | None = field(repr=False)
    started_at: datetime


@dataclass(frozen=True, slots=True)
class NodeHealth:
    id: int
    status: HealthStatus
    last_checked_at: datetime | None
    last_seen_at: datetime | None


@dataclass(frozen=True, slots=True)
class HealthRefresh:
    checked: tuple[NodeHealth, ...]
    skipped: tuple[int, ...]
