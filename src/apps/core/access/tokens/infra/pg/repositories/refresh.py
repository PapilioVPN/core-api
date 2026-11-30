"""Atomic refresh-consumption insertion without transaction ownership."""

from datetime import datetime

from papilio.infra.db.repositories.backends.postgresql import (
    PGPersistenceRepository,
)
from sqlalchemy import delete, select
from sqlalchemy.dialects.postgresql import insert
from sqlmodel import col

from src.apps.core.access.tokens.domain.models.db import RefreshUseModel
from src.apps.core.access.tokens.infra.pg.tables import RefreshUseTable


class RefreshUseRepository(PGPersistenceRepository[RefreshUseModel]):
    table = RefreshUseTable

    async def insert_if_absent(
        self, data: RefreshUseModel
    ) -> RefreshUseModel | None:
        """Insert one identity without changing an existing consumption record.

        Args:
            data: Trusted audience, token identity and original expiration.

        Returns:
            The inserted record or None on a unique conflict. The caller owns
            commit and rollback. No SELECT or retry.
        """
        stmt = (
            insert(self.table)
            .values(data.to_row())
            .on_conflict_do_nothing(constraint="uq_refresh_use")
            .returning(self.table)
        )
        result = await self.uow.execute(stmt)
        inserted = result.scalar_one_or_none()
        return inserted

    async def remove_expired(
        self, *, before: datetime, limit: int
    ) -> tuple[RefreshUseModel, ...]:
        """Remove a bounded set of records whose supplied expiry has passed.

        Args:
            before: Explicit aware cutoff; expiration policy stays in app.
            limit: Trusted maximum records removed in this one statement.

        Returns:
            Removed records; unexpired records are preserved. The caller owns
            validation and commit.
        """
        ids = (
            select(col(self.table.id))
            .where(col(self.table.expires_at) <= before)
            .order_by(col(self.table.expires_at), col(self.table.id))
            .limit(limit)
        )
        stmt = (
            delete(self.table)
            .where(col(self.table.id).in_(ids))
            .returning(self.table)
        )
        result = await self.uow.execute(stmt)
        removed = tuple(result.scalars())
        return removed
