"""Read filter options for the catalog collection."""

from papilio.infra.db.repositories.backends.postgresql import PGReader
from sqlalchemy import func, select
from sqlmodel import col

from src.apps.shop.products.catalogs.domain.enums.status import CatalogStatus
from src.apps.shop.products.catalogs.domain.models.search import (
    CatalogOptions,
    Choice,
)
from src.apps.shop.products.services.infra.pg.tables import ServiceTable

from ..tables import CatalogTable


class CatalogFilterReader(PGReader):
    async def get_options(self) -> CatalogOptions:
        """Return used choices, their counts and the full rial price range."""
        table = CatalogTable
        id, title = col(ServiceTable.id), col(ServiceTable.title)
        stmt = (
            select(id, title, func.count())
            .select_from(table)
            .join(ServiceTable, id == col(table.service_id))
            .group_by(id, title)
            .order_by(id)
        )
        result = await self.uow.execute(stmt)
        services = [Choice(*row) for row in result.tuples()]

        status = col(table.status)
        stmt = select(status, func.count()).group_by(status)
        result = await self.uow.execute(stmt)
        counts = dict(result.tuples().all())
        statuses = [
            Choice(state.value, state.fa, count)
            for state in CatalogStatus
            if (count := counts.get(state)) is not None
        ]

        volume, duration = col(table.volume_id), col(table.duration_id)
        price = col(table.price)
        stmt = select(
            func.min(price),
            func.max(price),
            func.count().filter(volume.is_(None)),
            func.count().filter(volume.is_not(None)),
            func.count().filter(duration.is_not(None)),
            func.count().filter(duration.is_(None)),
        )
        result = await self.uow.execute(stmt)
        low, high, unlimited, limited, expiring, permanent = (
            result.tuples().one()
        )
        return CatalogOptions(
            services=services,
            statuses=statuses,
            volumes=[
                Choice(value, label, count)
                for value, label, count in (
                    (True, "نامحدود", unlimited),
                    (False, "حجمی", limited),
                )
                if count
            ],
            expiries=[
                Choice(value, label, count)
                for value, label, count in (
                    (True, "مدت‌دار", expiring),
                    (False, "بدون انقضا", permanent),
                )
                if count
            ],
            min_price=low,
            max_price=high,
        )
