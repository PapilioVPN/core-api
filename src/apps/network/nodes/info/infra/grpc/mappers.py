"""Map protobuf presence and sampling times to the node info model."""

from datetime import UTC, datetime

from ...domain.models.host import Cpu, HostInfo, Memory, Network, Storage
from .v1.host_pb2 import (
    CPUSnapshot,
    MemorySnapshot,
    NetworkSnapshot,
    StorageSnapshot,
    SystemSnapshot,
)


class HostMapper:
    @staticmethod
    def cpu(data: CPUSnapshot) -> Cpu:
        return Cpu(
            busy_percent=data.busy_percent,
            steal_percent=(
                data.steal_percent if data.HasField("steal_percent") else None
            ),
            window_milliseconds=data.window_milliseconds,
            observed_at=(
                data.observed_at.ToDatetime(UTC)
                if data.HasField("observed_at")
                else None
            ),
        )

    @staticmethod
    def memory(data: MemorySnapshot) -> Memory:
        return Memory(
            total_bytes=data.total_bytes,
            available_bytes=(
                data.available_bytes
                if data.HasField("available_bytes")
                else None
            ),
            used_bytes=data.used_bytes
            if data.HasField("used_bytes")
            else None,
            swap_total_bytes=data.swap_total_bytes,
            swap_free_bytes=data.swap_free_bytes,
        )

    @staticmethod
    def storage(data: StorageSnapshot) -> Storage:
        return Storage(
            path=data.path,
            total_bytes=data.total_bytes,
            used_bytes=data.used_bytes,
            available_bytes=data.available_bytes,
            read_only=data.read_only,
        )

    @staticmethod
    def network(data: NetworkSnapshot) -> Network:
        return Network(
            rx_bytes_per_second=data.rx_bytes_per_second,
            tx_bytes_per_second=data.tx_bytes_per_second,
            window_milliseconds=data.window_milliseconds,
            observed_at=(
                data.observed_at.ToDatetime(UTC)
                if data.HasField("observed_at")
                else None
            ),
        )

    @classmethod
    def info(
        cls, node_id: int, data: SystemSnapshot, received_at: datetime
    ) -> HostInfo:
        return HostInfo(
            node_id=node_id,
            received_at=received_at,
            logical_cpu_count=data.logical_cpu_count,
            uptime_seconds=(
                data.uptime_seconds
                if data.HasField("uptime_seconds")
                else None
            ),
            cpu=cls.cpu(data.cpu) if data.HasField("cpu") else None,
            memory=cls.memory(data.memory)
            if data.HasField("memory")
            else None,
            storage=cls.storage(data.storage)
            if data.HasField("storage")
            else None,
            network=cls.network(data.network)
            if data.HasField("network")
            else None,
        )
