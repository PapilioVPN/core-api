"""Read and update the connection observations in the node registry table."""

from datetime import timedelta

from papilio.infra.db.uow import PGUnitOfWork
from sqlalchemy import DateTime, and_, func, or_, select, update
from sqlmodel import col

from src.apps.network.nodes.registry.infra.pg.tables import NodeTable

from ....domain.enums.status import HealthStatus
from ....domain.models.check import HealthTarget, NodeHealth

TARGET_FIELDS = (
    col(NodeTable.id),
    col(NodeTable.address),
    col(NodeTable.port),
    col(NodeTable.is_enabled),
    col(NodeTable.connection_revision),
    col(NodeTable.default_timeout),
    col(NodeTable.api_key_ciphertext),
    col(NodeTable.ca_pem),
)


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
            *TARGET_FIELDS,
            func.statement_timestamp(type_=DateTime(timezone=True)),
        ).where(col(table.id) == id)
        result = await self.uow.execute(stmt)
        row = result.tuples().one_or_none()
        return HealthTarget(*row) if row else None

    async def claim(
        self, *, cooldown: timedelta, limit: int
    ) -> tuple[HealthTarget, ...]:
        """Reserve enabled endpoints in oldest-first order for one pass."""
        table = NodeTable
        id = col(table.id)
        started = col(table.probe_started_at)
        now = func.statement_timestamp(type_=DateTime(timezone=True))
        due = and_(
            col(table.is_enabled),
            col(table.api_key_ciphertext).is_not(None),
            or_(started.is_(None), started <= now - cooldown),
        )
        targets = (
            select(id)
            .where(due)
            .order_by(started.nulls_first(), id)
            .limit(limit)
        )
        stmt = (
            update(table)
            .where(id.in_(targets), due)
            .values(probe_started_at=now, updated_at=col(table.updated_at))
            .returning(*TARGET_FIELDS, now)
        )
        result = await self.uow.execute(stmt)
        return tuple(HealthTarget(*row) for row in result.tuples())

    async def record(
        self, target: HealthTarget, status: HealthStatus
    ) -> NodeHealth | None:
        """Persist only if the endpoint and check order are still current."""
        table = NodeTable
        started = col(table.probe_started_at)
        checked = col(table.last_checked_at)
        last_seen = col(table.last_seen_at)
        now = func.statement_timestamp()
        stmt = (
            update(table)
            .where(
                col(table.id) == target.id,
                col(table.is_enabled).is_(True),
                col(table.connection_revision) == target.revision,
                or_(
                    started.is_(None),
                    started < target.started_at,
                    and_(
                        started == target.started_at,
                        or_(checked.is_(None), checked < started),
                    ),
                ),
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
