"""Pure availability policy for measured health probes."""

from src.apps.core.system.health.domain.models.pg import PostgresServerTime
from src.apps.core.system.health.domain.models.services import (
    HealthResult,
    MeasuredResult,
)


class HealthMapper:
    """Map measured values to health statuses."""

    @staticmethod
    def ping(result: MeasuredResult[bool]) -> HealthResult[bool]:
        """Represent a measured probe as availability data.

        Args:
            result: Original boolean probe and attempt duration.

        Returns:
            Availability, original value and elapsed milliseconds.
        """
        return HealthResult(
            status="ok" if result.value else "nok",
            value=result.value,
            duration_ms=result.duration_ms,
        )

    @staticmethod
    def server_time(
        result: MeasuredResult[PostgresServerTime | None],
    ) -> HealthResult[PostgresServerTime | None]:
        """Represent an available PG clock or an unavailable connection.

        Args:
            result: PG snapshot or None, with measured attempt milliseconds.

        Returns:
            Status ok/nok, original snapshot or None, and attempt duration.
        """
        return HealthResult(
            status="ok" if result.value is not None else "nok",
            value=result.value,
            duration_ms=result.duration_ms,
        )
