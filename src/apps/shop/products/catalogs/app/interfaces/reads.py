"""Catalog reads exposed to the panel."""

from collections.abc import Sequence
from typing import Protocol

from src.apps.shop.products.catalogs.domain.dtos.search import CatalogSearch
from src.apps.shop.products.catalogs.domain.models.detail import CatalogDetail
from src.apps.shop.products.catalogs.domain.models.form import CatalogForm
from src.apps.shop.products.catalogs.domain.models.search import (
    CatalogSearchResult,
)


class ICatalogReaderService(Protocol):
    async def get_by_id(self, id: int) -> CatalogDetail: ...

    async def get_by_ids(
        self, ids: Sequence[int]
    ) -> Sequence[CatalogDetail]: ...


class ICatalogSearchService(Protocol):
    async def search(self, data: CatalogSearch) -> CatalogSearchResult: ...


class ICatalogFormService(Protocol):
    async def form(self, per_page: int) -> CatalogForm: ...
