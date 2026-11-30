"""A catalog page and filter choices over matching titles."""

from dataclasses import dataclass

from papilio.schemas.results import PagedType

from src.apps.shop.products.catalogs.domain.models.db import CatalogModel


@dataclass(frozen=True, slots=True)
class Choice:
    id: int | str | bool
    label: str
    count: int


@dataclass(frozen=True, slots=True)
class CatalogOptions:
    services: list[Choice]
    statuses: list[Choice]
    volumes: list[Choice]
    expiries: list[Choice]
    min_price: int | None
    max_price: int | None


@dataclass(frozen=True, slots=True)
class CatalogSearchResult:
    page: PagedType[CatalogModel]
    options: CatalogOptions
