"""Read the readiness signal from a registered management endpoint."""

from typing import Protocol

from ...domain.enums.status import HealthStatus
from ...domain.models.check import HealthTarget


class IHealthGateway(Protocol):
    async def check(self, target: HealthTarget) -> HealthStatus | None: ...
