"""Synchronous host observations used by the measured services."""

from pathlib import Path
from typing import Protocol

from src.apps.core.system.info.domain.models.network import (
    NetworkInterface,
    NetworkIoCounters,
)
from src.apps.core.system.info.domain.models.processes import (
    ProcessInfo,
    ProcessListing,
)
from src.apps.core.system.info.domain.models.resources import (
    CoreCpuUsage,
    CpuInfo,
    CpuUsage,
    HostInfo,
    MemoryInfo,
    RuntimeInfo,
    SwapInfo,
    UserSession,
)
from src.apps.core.system.info.domain.models.sensors import (
    BatteryInfo,
    FanSpeed,
    Temperature,
)
from src.apps.core.system.info.domain.models.storage import (
    DiskIoCounters,
    DiskPartition,
    DiskUsage,
)


class ISystemResourcesReader(Protocol):
    def read_host(self) -> HostInfo: ...

    def read_runtime(self) -> RuntimeInfo: ...

    def read_sessions(self) -> tuple[UserSession, ...]: ...

    def read_cpu(self) -> CpuInfo: ...

    def read_cpu_usage(self, sample_seconds: float) -> CpuUsage: ...

    def read_core_usage(self, sample_seconds: float) -> CoreCpuUsage: ...

    def read_memory(self) -> MemoryInfo: ...

    def read_swap(self) -> SwapInfo: ...


class IDiskReader(Protocol):
    def read_partitions(
        self, *, include_virtual: bool = True
    ) -> tuple[DiskPartition, ...]: ...

    def read_usage(self, path: Path) -> DiskUsage: ...

    def read_io_counters(self) -> tuple[DiskIoCounters, ...] | None: ...

    def read_total_io_counters(self) -> DiskIoCounters | None: ...


class INetworkReader(Protocol):
    def read_interfaces(self) -> tuple[NetworkInterface, ...]: ...

    def read_io_counters(self) -> tuple[NetworkIoCounters, ...] | None: ...

    def read_total_io_counters(self) -> NetworkIoCounters | None: ...


class IProcessReader(Protocol):
    def read_process(self, process_id: int) -> ProcessInfo | None: ...

    def read_processes(self, *, limit: int) -> ProcessListing: ...

    def read_process_count(self) -> int: ...


class ISensorReader(Protocol):
    def read_temperatures(self) -> tuple[Temperature, ...] | None: ...

    def read_fans(self) -> tuple[FanSpeed, ...] | None: ...

    def read_battery(self) -> BatteryInfo | None: ...
