"""Select due nodes and persist or read aligned host observations."""

from collections.abc import Sequence
from datetime import datetime

from papilio.infra.db.repositories.backends.postgresql import (
    PGIdentifiedRepository,
)
from sqlalchemy import delete, or_, select, true
from sqlalchemy.dialects.postgresql import insert
from sqlmodel import col

from src.apps.network.nodes.registry.infra.pg.tables import NodeTable

from ....domain.models.chart import Window
from ....domain.models.collect import StatTarget
from ....domain.models.db import StatModel
from ..tables import NodeStatTable


class StatsRepository(PGIdentifiedRepository[StatModel]):
    table = NodeStatTable

    async def due(self, bucket: datetime, limit: int) -> Sequence[StatTarget]:
        """Select up to one batch of the least recently sampled endpoints."""
        node = NodeTable
        table = self.table
        at = col(table.bucket_at)
        last = (
            select(at)
            .where(col(table.node_id) == col(node.id))
            .order_by(at.desc())
            .limit(1)
            .lateral()
        )
        previous = last.c.bucket_at
        stmt = (
            select(node)
            .outerjoin(last, true())
            .where(
                col(node.is_enabled),
                col(node.api_key_ciphertext).is_not(None),
                or_(previous.is_(None), previous < bucket),
            )
            .order_by(previous.nulls_first(), col(node.id))
            .limit(limit)
        )
        result = await self.uow.execute(stmt)
        return tuple(
            StatTarget(row, row.connection_revision)
            for row in result.scalars()
        )

    async def save(self, data: Sequence[StatModel]) -> Sequence[StatModel]:
        """Insert a collected batch and return only newly stored rows."""
        stored: Sequence[StatModel] = ()
        if data:
            table = self.table
            stmt = (
                insert(table)
                .values([row.model_dump(exclude={"id"}) for row in data])
                .on_conflict_do_nothing(constraint="uq_node_stats_bucket")
                .returning(table)
            )
            result = await self.uow.execute(stmt)
            stored = result.scalars().all()
        return stored

    async def read(self, id: int, window: Window) -> Sequence[StatModel]:
        """Read one node's ordered observations in the chart window."""
        table = self.table
        at = col(table.bucket_at)
        received = col(table.received_at)
        stmt = (
            select(table)
            .where(
                col(table.node_id) == id,
                at >= window.start,
                at < window.end,
                or_(received.is_(None), received < window.end),
            )
            .order_by(at.asc())
        )
        result = await self.uow.execute(stmt)
        return result.scalars().all()

    async def prune(self, before: datetime, limit: int) -> tuple[int, ...]:
        """Delete one bounded set of expired observations."""
        table = self.table
        id = col(table.id)
        at = col(table.bucket_at)
        due = select(id).where(at < before).order_by(at, id).limit(limit)
        stmt = delete(table).where(id.in_(due)).returning(id)
        result = await self.uow.execute(stmt)
        return tuple(result.scalars())
