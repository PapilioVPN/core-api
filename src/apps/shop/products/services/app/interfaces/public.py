"""Storefront reads for services."""

from typing import Protocol

from papilio.schemas.results import PagedType

from src.apps.shop.products.services.domain.dtos.public import (
    PublicServiceSearch,
)
from src.apps.shop.products.services.domain.models.public import PublicService


class IPublicServiceSearchService(Protocol):
    async def search(
        self, data: PublicServiceSearch
    ) -> PagedType[PublicService]: ...
