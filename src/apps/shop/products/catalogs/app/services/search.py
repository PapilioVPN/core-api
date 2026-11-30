"""Read filtered catalog offers and their current search options."""

from src.apps.shop.products.catalogs.app.interfaces.repositories import (
    ICatalogSearchReader,
)
from src.apps.shop.products.catalogs.domain.dtos.search import CatalogSearch
from src.apps.shop.products.catalogs.domain.models.search import (
    CatalogSearchResult,
)


class CatalogSearchService:
    def __init__(self, reader: ICatalogSearchReader) -> None:
        """Bind SQL search on the current request's UoW."""
        self.reader = reader

    async def search(self, data: CatalogSearch) -> CatalogSearchResult:
        """Read the selected page and options for the current search text.

        Args:
            data: Validated filters, paging and sorting.

        Returns:
            Matching page, filter counts and price bounds before selections.
        """
        page = await self.reader.search(
            data, limit=data.per_page, offset=(data.page - 1) * data.per_page
        )
        options = await self.reader.options(data.q)
        return CatalogSearchResult(page=page, options=options)
