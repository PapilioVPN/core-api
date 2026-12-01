"""Host data supplied by the Node management API."""

from dataclasses import dataclass
from datetime import datetime

from ..enums.status import InfoStatus


@dataclass(frozen=True, slots=True)
class Cpu:
    busy_percent: float
    steal_percent: float | None
    window_milliseconds: int
    observed_at: datetime | None


@dataclass(frozen=True, slots=True)
class Memory:
    total_bytes: int
    available_bytes: int | None
    used_bytes: int | None
    swap_total_bytes: int
    swap_free_bytes: int


@dataclass(frozen=True, slots=True)
class Storage:
    path: str
    total_bytes: int
    used_bytes: int
    available_bytes: int
    read_only: bool


@dataclass(frozen=True, slots=True)
class Network:
    rx_bytes_per_second: int
    tx_bytes_per_second: int
    window_milliseconds: int
    observed_at: datetime | None


@dataclass(frozen=True, slots=True)
class HostInfo:
    node_id: int
    received_at: datetime
    uptime_seconds: int | None
    logical_cpu_count: int
    cpu: Cpu | None
    memory: Memory | None
    storage: Storage | None
    network: Network | None


@dataclass(frozen=True, slots=True)
class InfoResult:
    status: InfoStatus
    info: HostInfo | None = None
