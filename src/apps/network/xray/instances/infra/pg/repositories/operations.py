"""Admit and transition Xray operations with native PostgreSQL writes."""

from datetime import datetime
from uuid import UUID

from papilio.infra.db.repositories.backends.postgresql import (
    PGPersistenceRepository,
)
from sqlalchemy import case, update
from sqlalchemy.dialects.postgresql import insert
from sqlmodel import col

from ....domain.enums.operations import (
    OperationAction,
    OperationReason,
    OperationState,
)
from ....domain.models.db import XrayOperationModel
from ....domain.models.operations import OperationOutcome
from ..tables import XrayOperationTable


class OperationRepository(PGPersistenceRepository[XrayOperationModel]):
    table = XrayOperationTable

    async def find_request(
        self, node_id: int, instance_id: str, key: UUID
    ) -> XrayOperationModel | None:
        row = await self.get_one(
            col(self.table.node_id) == node_id,
            col(self.table.instance_id) == instance_id,
            col(self.table.request_key) == key,
        )
        return row

    async def find_operation(
        self, node_id: int, instance_id: str, id: int, action: OperationAction
    ) -> XrayOperationModel | None:
        row = await self.get_one(
            col(self.table.id) == id,
            col(self.table.node_id) == node_id,
            col(self.table.instance_id) == instance_id,
            col(self.table.action) == action,
        )
        return row

    async def admit(
        self, data: XrayOperationModel
    ) -> XrayOperationModel | None:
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
    ) -> XrayOperationModel | None:
        """Release an elapsed running attempt as unknown."""
        table = self.table
        stmt = (
            update(table)
            .where(
                col(table.node_id) == node_id,
                col(table.instance_id) == instance_id,
                col(table.state) == OperationState.RUNNING,
                col(table.deadline_at) <= now,
            )
            .values(
                state=OperationState.UNKNOWN,
                reason=case(
                    (
                        col(table.action) == OperationAction.STOP,
                        OperationReason.STOP_EXPIRED,
                    ),
                    else_=OperationReason.START_EXPIRED,
                ),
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
        self,
        id: int,
        action: OperationAction,
        *,
        now: datetime,
        deadline: datetime,
    ) -> XrayOperationModel | None:
        """Claim the operation only on its first delivered attempt."""
        table = self.table
        stmt = (
            update(table)
            .where(
                col(table.id) == id,
                col(table.action) == action,
                col(table.state) == OperationState.QUEUED,
            )
            .values(
                state=OperationState.RUNNING,
                started_at=now,
                deadline_at=deadline,
            )
            .returning(table)
            .execution_options(synchronize_session=False)
        )
        result = await self.uow.execute(stmt)
        return result.scalar_one_or_none()

    async def finish(
        self, id: int, outcome: OperationOutcome, *, now: datetime
    ) -> XrayOperationModel | None:
        """Store a result while the claimed attempt still owns completion."""
        table = self.table
        stmt = (
            update(table)
            .where(
                col(table.id) == id,
                col(table.state) == OperationState.RUNNING,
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
