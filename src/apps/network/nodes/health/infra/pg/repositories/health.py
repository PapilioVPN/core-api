"""Read and update the connection observations in the node registry table."""

from papilio.infra.db.uow import PGUnitOfWork
from sqlalchemy import DateTime, func, or_, select, update
from sqlmodel import col

from src.apps.network.nodes.registry.infra.pg.tables import NodeTable

from ....domain.enums.status import HealthStatus
from ....domain.models.check import HealthTarget, NodeHealth


class HealthRepository:
    def __init__(self, uow: PGUnitOfWork) -> None:
        self.uow = uow

    async def get(self, id: int) -> NodeHealth | None:
        """Fetch current health fields without loading credentials."""
        table = NodeTable
        stmt = select(
            col(table.id),
            col(table.connection_status),
            col(table.last_checked_at),
            col(table.last_seen_at),
        ).where(col(table.id) == id)
        result = await self.uow.execute(stmt)
        row = result.tuples().one_or_none()
        return (
            NodeHealth(row[0], HealthStatus(row[1]), row[2], row[3])
            if row
            else None
        )

    async def find_target(self, id: int) -> HealthTarget | None:
        """Read the endpoint, its revision and the check start time."""
        table = NodeTable
        stmt = select(
            col(table.id),
            col(table.address),
            col(table.port),
            col(table.is_enabled),
            col(table.connection_revision),
            col(table.default_timeout),
            col(table.api_key_ciphertext),
            col(table.ca_pem),
            func.statement_timestamp(type_=DateTime(timezone=True)),
        ).where(col(table.id) == id)
        result = await self.uow.execute(stmt)
        row = result.tuples().one_or_none()
        return HealthTarget(*row) if row else None

    async def record(
        self, target: HealthTarget, status: HealthStatus
    ) -> NodeHealth | None:
        """Persist only if the endpoint and check order are still current."""
        table = NodeTable
        started = col(table.probe_started_at)
        last_seen = col(table.last_seen_at)
        now = func.statement_timestamp()
        stmt = (
            update(table)
            .where(
                col(table.id) == target.id,
                col(table.is_enabled).is_(True),
                col(table.connection_revision) == target.revision,
                or_(started.is_(None), started < target.started_at),
            )
            .values(
                probe_started_at=target.started_at,
                connection_status=status.value,
                last_checked_at=now,
                last_seen_at=now
                if status is HealthStatus.REACHABLE
                else last_seen,
                updated_at=col(table.updated_at),
            )
            .returning(
                col(table.id),
                col(table.connection_status),
                col(table.last_checked_at),
                last_seen,
            )
        )
        result = await self.uow.execute(stmt)
        row = result.tuples().one_or_none()
        return (
            NodeHealth(row[0], HealthStatus(row[1]), row[2], row[3])
            if row
            else None
        )
