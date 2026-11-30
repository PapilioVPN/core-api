"""Measured PostgreSQL health operations on the client's owning loop."""

from src.apps.core.system.health.app.interfaces.probes import IPostgresProbe
from src.apps.core.system.health.app.services.measurement import Measurement
from src.apps.core.system.health.domain.models.pg import PostgresServerTime
from src.apps.core.system.health.domain.models.services import HealthResult


class PostgresHealthService:
    def __init__(self, postgres: IPostgresProbe) -> None:
        """Bind the PostgreSQL reader.

        Args:
            postgres: Native async reader owned by the application.

        Returns:
            None.
        """
        self.postgres = postgres

    async def ping(self) -> HealthResult[bool]:
        """Measure a PostgreSQL probe without moving its client to a worker.

        Args:
            None.

        Returns:
            Status ok/nok, boolean availability and attempt milliseconds.
        """
        measured = await Measurement.run(self.postgres.ping)
        result = HealthResult(
            status="ok" if measured.value else "nok",
            value=measured.value,
            duration_ms=measured.duration_ms,
        )
        return result

    async def read_server_time(
        self,
    ) -> HealthResult[PostgresServerTime | None]:
        """Measure the focused PG time/timezone read on its owning loop.

        Args:
            None.

        Returns:
            Status ok with PG clock data, or nok with None, and milliseconds.
            Unexpected errors and cancellation propagate unchanged.
        """
        measured = await Measurement.run(self.postgres.read_server_time)
        result = HealthResult(
            status="ok" if measured.value is not None else "nok",
            value=measured.value,
            duration_ms=measured.duration_ms,
        )
        return result
