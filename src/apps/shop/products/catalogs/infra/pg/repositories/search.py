"""Read filtered catalog pages from PostgreSQL."""

from papilio.infra.db.repositories.backends.postgresql import PGReader
from papilio.infra.db.tools.read import fetch_page
from papilio.schemas.results import PagedType

from src.apps.shop.products.catalogs.domain.dtos.search import CatalogSearch
from src.apps.shop.products.catalogs.domain.models.db import CatalogModel
from src.apps.shop.products.catalogs.infra.pg.sql.search import (
    CatalogSearchSQL,
)


class CatalogSearchReader(PGReader):
    async def search(
        self, data: CatalogSearch, *, limit: int, offset: int
    ) -> PagedType[CatalogModel]:
        """Read a filtered page for the administrator panel.

        Args:
            data: Validated search predicates and sort selection.
            limit: Maximum number of offers to retrieve.
            offset: Number of matching offers to skip.

        Returns:
            Matching catalogs and their total before pagination.
        """
        stmt = CatalogSearchSQL.select(data)
        page = await fetch_page(
            self.uow,
            stmt,
            limit=limit,
            offset=offset,
        )
        return page
