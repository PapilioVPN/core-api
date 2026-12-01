"""Read filter options for the audit collection."""

from papilio.infra.db.repositories.backends.postgresql import PGReader
from sqlalchemy import func, select
from sqlmodel import col

from src.apps.core.access.audit.domain.enums.actions import AuditAction
from src.apps.core.access.audit.domain.models.search import AuditOptions
from src.apps.core.access.audit.infra.pg.tables import AuditTable


class AuditFilterReader(PGReader):
    async def get_options(self) -> AuditOptions:
        """Return actor and action counts and UTC bounds for audit history."""
        actor = col(AuditTable.actor_id)
        stmt = select(actor, func.count()).group_by(actor).order_by(actor)
        actors = await self.uow.execute(stmt)

        action = col(AuditTable.action)
        stmt = select(action, func.count()).group_by(action).order_by(action)
        actions = await self.uow.execute(stmt)

        time = col(AuditTable.created_at)
        stmt = select(func.min(time), func.max(time))
        bounds = await self.uow.execute(stmt)
        first, last = bounds.tuples().one()
        return AuditOptions(
            actors=dict(actors.tuples().all()),
            actions={
                AuditAction(key): count for key, count in actions.tuples()
            },
            first=first,
            last=last,
        )
