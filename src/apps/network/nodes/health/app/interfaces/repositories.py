"""Database operations for one node readiness check."""

from typing import Protocol

from ...domain.enums.status import HealthStatus
from ...domain.models.check import HealthTarget, NodeHealth


class IHealthRepository(Protocol):
    async def get(self, id: int) -> NodeHealth | None: ...

    async def find_target(self, id: int) -> HealthTarget | None: ...

    async def record(
        self, target: HealthTarget, status: HealthStatus
    ) -> NodeHealth | None: ...
