"""Customer search contract for the administrator panel."""

from typing import Protocol

from papilio.schemas.results import PagedType

from src.apps.shop.customers.profiles.domain.models.db import CustomerModel

from ...domain.dtos.search import ProfileSearch


class IProfileSearch(Protocol):
    async def search(
        self, data: ProfileSearch
    ) -> PagedType[CustomerModel]: ...
