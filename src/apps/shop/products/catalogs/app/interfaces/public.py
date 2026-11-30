"""Public catalog queries for storefront consumers."""

from typing import Protocol

from papilio.schemas.results import PagedType

from src.apps.shop.products.catalogs.domain.dtos.public import (
    ServiceCatalogSearch,
)
from src.apps.shop.products.catalogs.domain.models.public import PublicCatalog


class IPublicCatalogReaderService(Protocol):
    async def get_by_id(self, id: int) -> PublicCatalog: ...


class IServiceCatalogSearchService(Protocol):
    async def search(
        self, service_id: int, data: ServiceCatalogSearch
    ) -> PagedType[PublicCatalog]: ...
