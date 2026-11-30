"""Catalog writes with service and term resolution."""

from typing import Protocol

from src.apps.shop.products.catalogs.domain.dtos.create import CatalogCreate
from src.apps.shop.products.catalogs.domain.dtos.update import CatalogUpdate
from src.apps.shop.products.catalogs.domain.models.db import CatalogModel


class ICatalogCreateService(Protocol):
    async def create(self, data: CatalogCreate) -> CatalogModel: ...


class ICatalogUpdateService(Protocol):
    async def update(self, id: int, data: CatalogUpdate) -> CatalogModel: ...
