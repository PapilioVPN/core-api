"""Persistence and projection contracts for catalog services."""

from collections.abc import Mapping, Sequence
from typing import Protocol

from papilio.schemas.results import PagedType

from src.apps.shop.products.catalogs.domain.dtos.public import (
    ServiceCatalogSearch,
)
from src.apps.shop.products.catalogs.domain.dtos.search import CatalogSearch
from src.apps.shop.products.catalogs.domain.models.db import CatalogModel
from src.apps.shop.products.catalogs.domain.models.detail import CatalogDetail
from src.apps.shop.products.catalogs.domain.models.public import PublicCatalog
from src.apps.shop.products.catalogs.domain.models.search import CatalogOptions


class ICatalogRepository(Protocol):
    async def get_by_id(self, id: int) -> CatalogModel | None: ...

    async def get_by_ids(
        self, ids: Sequence[int]
    ) -> Sequence[CatalogModel]: ...

    async def create(self, data: CatalogModel) -> CatalogModel: ...

    async def update_by_id(
        self, id: int, changes: Mapping[str, object]
    ) -> CatalogModel | None: ...

    async def remove_by_id(self, id: int) -> CatalogModel | None: ...


class ICatalogReader(Protocol):
    async def get_by_id(self, id: int) -> CatalogDetail | None: ...

    async def get_by_ids(
        self, ids: Sequence[int]
    ) -> Sequence[CatalogDetail]: ...


class ICatalogSearchReader(Protocol):
    async def search(
        self, data: CatalogSearch, *, limit: int, offset: int
    ) -> PagedType[CatalogModel]: ...


class ICatalogFilterReader(Protocol):
    async def get_options(self) -> CatalogOptions: ...


class IPublicCatalogReader(Protocol):
    async def get_by_id(self, id: int) -> PublicCatalog | None: ...


class IServiceCatalogReader(Protocol):
    async def search(
        self,
        service_id: int,
        data: ServiceCatalogSearch,
        *,
        limit: int,
        offset: int,
    ) -> PagedType[PublicCatalog] | None: ...
