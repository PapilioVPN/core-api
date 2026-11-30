"""Measured Redis health operations on the client's owning loop."""

from src.apps.core.system.health.app.interfaces.probes import IRedisProbe
from src.apps.core.system.health.app.services.measurement import Measurement
from src.apps.core.system.health.domain.models.services import HealthResult


class RedisHealthService:
    def __init__(self, redis: IRedisProbe) -> None:
        """Bind the native async probe.

        Args:
            redis: Application-owned Redis probe.

        Returns:
            None.
        """
        self.redis = redis

    async def ping(self) -> HealthResult[bool]:
        """Measure the probe and report availability.

        Args:
            None.

        Returns:
            Status ok/nok, boolean availability and attempt milliseconds.
        """
        measured = await Measurement.run(self.redis.ping)
        result = HealthResult(
            status="ok" if measured.value else "nok",
            value=measured.value,
            duration_ms=measured.duration_ms,
        )
        return result
