"""Admit and transition Xray Start operations with native PostgreSQL writes."""

from datetime import datetime
from uuid import UUID

from papilio.infra.db.repositories.backends.postgresql import (
    PGPersistenceRepository,
)
from sqlalchemy import update
from sqlalchemy.dialects.postgresql import insert
from sqlmodel import col

from ....domain.enums.start import StartReason, StartState
from ....domain.models.db import XrayStartOperationModel
from ....domain.models.start import StartOutcome
from ..tables import XrayStartOperationTable


class StartRepository(PGPersistenceRepository[XrayStartOperationModel]):
    table = XrayStartOperationTable

    async def find_request(
        self, node_id: int, instance_id: str, key: UUID
    ) -> XrayStartOperationModel | None:
        row = await self.get_one(
            col(self.table.node_id) == node_id,
            col(self.table.instance_id) == instance_id,
            col(self.table.request_key) == key,
        )
        return row

    async def find_operation(
        self, node_id: int, instance_id: str, id: int
    ) -> XrayStartOperationModel | None:
        row = await self.get_one(
            col(self.table.id) == id,
            col(self.table.node_id) == node_id,
            col(self.table.instance_id) == instance_id,
        )
        return row

    async def admit(
        self, data: XrayStartOperationModel
    ) -> XrayStartOperationModel | None:
        """Return the inserted operation if both admission keys are free."""
        stmt = (
            insert(self.table)
            .values(data.to_row())
            .on_conflict_do_nothing()
            .returning(self.table)
        )
        result = await self.uow.execute(stmt)
        return result.scalar_one_or_none()

    async def expire(
        self, node_id: int, instance_id: str, now: datetime
    ) -> XrayStartOperationModel | None:
        """Release an elapsed running attempt as unknown."""
        table = self.table
        stmt = (
            update(table)
            .where(
                col(table.node_id) == node_id,
                col(table.instance_id) == instance_id,
                col(table.state) == StartState.RUNNING,
                col(table.deadline_at) <= now,
            )
            .values(
                state=StartState.UNKNOWN,
                reason=StartReason.EXPIRED,
                finished_at=col(table.deadline_at),
            )
            .returning(table)
            .execution_options(
                populate_existing=True, synchronize_session=False
            )
        )
        result = await self.uow.execute(stmt)
        return result.scalar_one_or_none()

    async def claim(
        self, id: int, *, now: datetime, deadline: datetime
    ) -> XrayStartOperationModel | None:
        """Claim the operation only on its first delivered attempt."""
        table = self.table
        stmt = (
            update(table)
            .where(col(table.id) == id, col(table.state) == StartState.QUEUED)
            .values(
                state=StartState.RUNNING, started_at=now, deadline_at=deadline
            )
            .returning(table)
            .execution_options(synchronize_session=False)
        )
        result = await self.uow.execute(stmt)
        return result.scalar_one_or_none()

    async def finish(
        self, id: int, outcome: StartOutcome, *, now: datetime
    ) -> XrayStartOperationModel | None:
        """Store a result while the claimed attempt still owns completion."""
        table = self.table
        stmt = (
            update(table)
            .where(
                col(table.id) == id,
                col(table.state) == StartState.RUNNING,
                col(table.deadline_at) > now,
            )
            .values(
                state=outcome.state,
                reason=outcome.reason,
                applied_config_sha256=outcome.applied_config_sha256,
                finished_at=now,
            )
            .returning(table)
            .execution_options(synchronize_session=False)
        )
        result = await self.uow.execute(stmt)
        return result.scalar_one_or_none()
