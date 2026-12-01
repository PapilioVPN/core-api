"""Read filtered catalog offers and their current search options."""

from src.apps.shop.products.catalogs.app.interfaces.repositories import (
    ICatalogFilterReader,
    ICatalogSearchReader,
)
from src.apps.shop.products.catalogs.domain.dtos.search import CatalogSearch
from src.apps.shop.products.catalogs.domain.models.search import (
    CatalogSearchResult,
)


class CatalogSearchService:
    def __init__(
        self, reader: ICatalogSearchReader, filters: ICatalogFilterReader
    ) -> None:
        """Bind search and filter reads on the current request's UoW."""
        self.reader = reader
        self.filters = filters

    async def search(self, data: CatalogSearch) -> CatalogSearchResult:
        """Read a filtered page and options for the catalog collection.

        Args:
            data: Validated filters, paging and sorting.

        Returns:
            Matching page, collection-wide filter counts and price bounds.
        """
        page = await self.reader.search(
            data, limit=data.per_page, offset=(data.page - 1) * data.per_page
        )
        options = await self.filters.get_options()
        return CatalogSearchResult(page=page, options=options)
