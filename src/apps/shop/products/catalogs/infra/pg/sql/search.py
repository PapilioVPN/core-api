"""Catalog search selection shared by hits and their count."""

from papilio.types.enums import SortOrder
from sqlalchemy import Select, or_, select
from sqlmodel import col

from src.apps.shop.products.catalogs.domain.dtos.search import CatalogSearch
from src.apps.shop.products.catalogs.domain.enums.sort import CatalogSort
from src.apps.shop.products.catalogs.infra.pg.tables import CatalogTable
from src.apps.shop.products.services.infra.pg.tables import ServiceTable


class CatalogSearchSQL:
    @staticmethod
    def select(data: CatalogSearch) -> Select[tuple[CatalogTable]]:
        """Select a page source with all chosen filters and stable ordering."""
        table = CatalogTable
        stmt = select(table)
        if data.q is not None:
            stmt = stmt.join(
                ServiceTable, col(ServiceTable.id) == col(table.service_id)
            ).where(
                or_(
                    col(table.title).icontains(data.q, autoescape=True),
                    col(ServiceTable.title).icontains(data.q, autoescape=True),
                )
            )
        if data.service_id is not None:
            stmt = stmt.where(col(table.service_id).in_(data.service_id))
        if data.status is not None:
            stmt = stmt.where(col(table.status).in_(data.status))
        if data.volume_id is not None:
            stmt = stmt.where(col(table.volume_id) == data.volume_id)
        if data.is_unlimited is not None:
            stmt = stmt.where(
                col(table.volume_id).is_(None) == data.is_unlimited
            )
        if data.duration_id is not None:
            stmt = stmt.where(col(table.duration_id) == data.duration_id)
        if data.has_expiry is not None:
            stmt = stmt.where(
                col(table.duration_id).is_not(None) == data.has_expiry
            )
        if data.min_price is not None:
            stmt = stmt.where(col(table.price) >= data.min_price)
        if data.max_price is not None:
            stmt = stmt.where(col(table.price) <= data.max_price)

        order = {
            CatalogSort.PRIORITY: col(table.priority),
            CatalogSort.TITLE: col(table.title),
            CatalogSort.PRICE: col(table.price),
            CatalogSort.CREATED_AT: col(table.created_at),
        }[data.sort_by]
        sort = (
            order.asc() if data.sort_order is SortOrder.ASC else order.desc()
        )
        return stmt.order_by(sort, col(table.id))
